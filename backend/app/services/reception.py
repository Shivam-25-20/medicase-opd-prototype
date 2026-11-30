"""Reception business logic: concurrency-safe appointments, OPD tokens, and encounters."""

from datetime import date, datetime, timezone
import secrets

from fastapi import HTTPException, status
from sqlalchemy import and_, select, text, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session, joinedload

from app.core.config import Settings
from app.db.base import utc_now
from app.models.hospital import Department, DoctorProfile
from app.models.patient import Appointment, Encounter, EncounterStatusHistory, OpdTokenSequence, Patient
from app.schemas.reception import AppointmentCreateRequest, AppointmentOut, EncounterOut
from app.services.audit import record_audit_event


DEPARTMENT_TOKEN_PREFIXES: dict[str, str] = {
    "GEN_MED": "GM",
    "ENT": "ENT",
    "ORTHO": "ORT",
    "DERM": "DRM",
    "PEDS": "PED",
}


def as_utc(dt: datetime) -> datetime:
    """Normalize naive or aware datetime to UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def generate_next_opd_token(db: Session, department: Department, service_date: date) -> tuple[int, str]:
    """Atomically increment the DB-backed token counter scoped to department and service date."""
    dialect_name = db.bind.dialect.name if db.bind is not None else "sqlite"
    if dialect_name == "postgresql":
        ins_stmt = (
            pg_insert(OpdTokenSequence)
            .values(department_id=department.id, service_date=service_date, last_token_number=0)
            .on_conflict_do_nothing(constraint="uq_token_seq_dept_date")
        )
    else:
        ins_stmt = (
            sqlite_insert(OpdTokenSequence)
            .values(department_id=department.id, service_date=service_date, last_token_number=0)
            .on_conflict_do_nothing(index_elements=["department_id", "service_date"])
        )
    db.execute(ins_stmt)

    upd_stmt = (
        update(OpdTokenSequence)
        .where(
            OpdTokenSequence.department_id == department.id,
            OpdTokenSequence.service_date == service_date,
        )
        .values(last_token_number=OpdTokenSequence.last_token_number + 1)
        .returning(OpdTokenSequence.last_token_number)
        .execution_options(synchronize_session=False)
    )
    row = db.execute(upd_stmt).one()
    token_num = int(row[0])
    prefix = DEPARTMENT_TOKEN_PREFIXES.get(department.code, department.code[:3].upper())
    return token_num, f"{prefix}-{token_num:03d}"


def serialize_appointment(appt: Appointment) -> AppointmentOut:
    """Convert Appointment ORM object to API schema."""
    return AppointmentOut(
        id=appt.id,
        appointment_code=appt.appointment_code,
        patient_id=appt.patient_id,
        patient_uhid=appt.patient.uhid if appt.patient else None,
        patient_name=appt.patient.full_name if appt.patient else None,
        department_id=appt.department_id,
        department_name=appt.department.name if appt.department else None,
        doctor_id=appt.doctor_id,
        doctor_name=appt.doctor.user.full_name if appt.doctor and appt.doctor.user else None,
        start_at=as_utc(appt.start_at),
        end_at=as_utc(appt.end_at),
        status=appt.status,
        reason=appt.reason,
        created_at=as_utc(appt.created_at),
    )


def serialize_encounter(enc: Encounter) -> EncounterOut:
    """Convert Encounter ORM object to API schema."""
    return EncounterOut(
        id=enc.id,
        encounter_code=enc.encounter_code,
        patient_id=enc.patient_id,
        patient_uhid=enc.patient.uhid if enc.patient else None,
        patient_name=enc.patient.full_name if enc.patient else None,
        department_id=enc.department_id,
        department_code=enc.department.code if enc.department else None,
        department_name=enc.department.name if enc.department else None,
        department_name_hi=enc.department.name_hi if enc.department else None,
        room_number=(
            enc.doctor.consultation_room
            if enc.doctor and enc.doctor.consultation_room
            else (enc.department.room_number if enc.department else None)
        ),
        doctor_id=enc.doctor_id,
        doctor_name=enc.doctor.user.full_name if enc.doctor and enc.doctor.user else None,
        appointment_id=enc.appointment_id,
        encounter_type=enc.encounter_type,
        service_date=enc.service_date,
        token_number=enc.token_number,
        token_display=enc.token_display,
        status=enc.status,
        selected_language=enc.selected_language,
        is_escalated=enc.is_escalated,
        created_at=as_utc(enc.created_at),
    )


def _validate_doctor_and_department(
    db: Session,
    department_id: int,
    doctor_id: int | None,
) -> tuple[Department, DoctorProfile | None]:
    department = db.scalar(select(Department).where(Department.id == department_id, Department.is_active.is_(True)))
    if department is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Active department not found.")

    doctor: DoctorProfile | None = None
    if doctor_id is not None:
        doctor = db.scalar(
            select(DoctorProfile)
            .options(joinedload(DoctorProfile.user))
            .where(DoctorProfile.id == doctor_id)
        )
        if doctor is None or not doctor.user.is_active or not doctor.is_available:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Available doctor not found.")
        if doctor.department_id != department.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Selected doctor does not belong to the selected department.",
            )
    return department, doctor


def create_appointment_atomic(
    db: Session,
    *,
    payload: AppointmentCreateRequest,
    actor_user_id: int | None,
    actor_role: str,
    ip_address: str,
) -> Appointment:
    """Book an appointment with transaction-level interval overlap checks."""
    start_utc = as_utc(payload.start_at)
    end_utc = as_utc(payload.end_at)
    if end_utc <= start_utc:
        raise HTTPException(status_code=400, detail="Appointment end_at must be after start_at.")

    dialect_name = db.bind.dialect.name if db.bind is not None else "sqlite"
    if dialect_name == "sqlite":
        # Close any prior read-only snapshot from auth lookup and acquire a write lock immediately.
        if db.in_transaction() and not db.new and not db.dirty and not db.deleted:
            db.rollback()
        db.execute(text("BEGIN IMMEDIATE"))

    patient = db.get(Patient, payload.patient_id)
    if patient is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found.")

    department, doctor = _validate_doctor_and_department(db, payload.department_id, payload.doctor_id)

    if dialect_name == "postgresql":
        if doctor is not None:
            db.scalar(select(DoctorProfile).where(DoctorProfile.id == doctor.id).with_for_update())
        db.scalar(select(Patient).where(Patient.id == patient.id).with_for_update())

    active_statuses = ("scheduled", "confirmed", "checked_in")

    # Interval overlap rule: existing.start_at < new_end AND existing.end_at > new_start
    if doctor is not None:
        doctor_conflict = db.scalar(
            select(Appointment).where(
                and_(
                    Appointment.doctor_id == doctor.id,
                    Appointment.status.in_(active_statuses),
                    Appointment.start_at < end_utc,
                    Appointment.end_at > start_utc,
                )
            )
        )
        if doctor_conflict is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Doctor already has an overlapping appointment in this time window.",
            )

    patient_conflict = db.scalar(
        select(Appointment).where(
            and_(
                Appointment.patient_id == patient.id,
                Appointment.status.in_(active_statuses),
                Appointment.start_at < end_utc,
                Appointment.end_at > start_utc,
            )
        )
    )
    if patient_conflict is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Patient already has an overlapping appointment in this time window.",
        )

    appt_code = f"APT-{start_utc.strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"
    appt = Appointment(
        appointment_code=appt_code,
        patient_id=patient.id,
        department_id=department.id,
        doctor_id=doctor.id if doctor else None,
        start_at=start_utc,
        end_at=end_utc,
        status="scheduled",
        reason=payload.reason.strip() if payload.reason else None,
        created_by_user_id=actor_user_id,
    )
    db.add(appt)
    db.flush()

    record_audit_event(
        db,
        event_type="appointment_created",
        actor_user_id=actor_user_id,
        actor_role=actor_role,
        target_type="appointment",
        target_id=str(appt.id),
        ip_address=ip_address,
        details={
            "appointment_code": appt.appointment_code,
            "department_id": department.id,
            "doctor_id": doctor.id if doctor else None,
        },
    )
    db.commit()

    loaded = db.scalar(
        select(Appointment)
        .options(
            joinedload(Appointment.patient),
            joinedload(Appointment.department),
            joinedload(Appointment.doctor).joinedload(DoctorProfile.user),
        )
        .where(Appointment.id == appt.id)
    )
    assert loaded is not None
    return loaded


def create_encounter_for_visit(
    db: Session,
    *,
    patient_id: int,
    department_id: int,
    doctor_id: int | None,
    encounter_type: str,
    selected_language: str,
    appointment_id: int | None,
    actor_user_id: int | None,
    actor_role: str,
    ip_address: str,
    settings: Settings,
    service_date_override: date | None = None,
) -> Encounter:
    """Create a walk-in or appointment encounter with an atomic DB-backed OPD token."""
    _ = settings
    dialect_name = db.bind.dialect.name if db.bind is not None else "sqlite"
    if dialect_name == "sqlite":
        if db.in_transaction() and not db.new and not db.dirty and not db.deleted:
            db.rollback()
        if not db.in_transaction():
            db.execute(text("BEGIN IMMEDIATE"))

    appointment: Appointment | None = None
    if appointment_id is not None:
        stmt_appt = select(Appointment).where(Appointment.id == appointment_id)
        if dialect_name == "postgresql":
            stmt_appt = stmt_appt.with_for_update()
        appointment = db.scalar(stmt_appt)
        if appointment is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found.")
        if appointment.status not in {"scheduled", "confirmed"}:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot check in appointment in status '{appointment.status}'.",
            )
        if db.scalar(select(Encounter).where(Encounter.appointment_id == appointment.id)) is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Appointment already checked in.")
        patient_id = appointment.patient_id
        department_id = appointment.department_id
        doctor_id = appointment.doctor_id

    patient = db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found.")

    department, doctor = _validate_doctor_and_department(db, department_id, doctor_id)

    svc_date = service_date_override or date.today()
    token_number, token_display = generate_next_opd_token(db, department, svc_date)
    enc_code = f"ENC-{svc_date.strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"

    encounter = Encounter(
        encounter_code=enc_code,
        patient_id=patient.id,
        department_id=department.id,
        doctor_id=doctor.id if doctor else None,
        appointment_id=appointment.id if appointment else None,
        encounter_type=encounter_type,
        service_date=svc_date,
        token_number=token_number,
        token_display=token_display,
        status="registered",
        selected_language=selected_language,
        created_by_user_id=actor_user_id,
    )
    db.add(encounter)
    db.flush()

    db.add(
        EncounterStatusHistory(
            encounter_id=encounter.id,
            from_status=None,
            to_status="registered",
            to_department_id=department.id,
            action=f"{encounter_type}_registered",
            notes=f"OPD token {token_display} issued.",
            actor_user_id=actor_user_id,
            created_at=utc_now(),
        )
    )

    if appointment is not None:
        appointment.status = "checked_in"

    record_audit_event(
        db,
        event_type="encounter_registered",
        actor_user_id=actor_user_id,
        actor_role=actor_role,
        target_type="encounter",
        target_id=str(encounter.id),
        encounter_id=encounter.id,
        ip_address=ip_address,
        details={
            "encounter_type": encounter_type,
            "token_display": token_display,
            "department_code": department.code,
        },
    )
    db.flush()
    return encounter
