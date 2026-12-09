from datetime import date
import json
from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.app.core.audit import log_audit_event
from backend.app.models.appointment import Appointment, AppointmentStatus
from backend.app.models.encounter import Encounter
from backend.app.models.patient import Patient
from backend.app.models.user import DoctorProfile, User, UserRole
from backend.app.models.vitals import AppointmentVitals
from backend.app.schemas.consultation import DoctorQueueRow
from backend.app.schemas.vitals import VitalsIn, VitalsOut


def _extract_cc_preview(structured_json: Optional[str]) -> Optional[str]:
    if not structured_json:
        return None
    try:
        data = json.loads(structured_json)
        cc = data.get("chief_complaint") or {}
        summary_text = (cc.get("content") or cc.get("summary_text") or "").strip()
        return summary_text[:180] if summary_text else None
    except Exception:
        return None


def serialize_doctor_queue_row(appt: Appointment) -> DoctorQueueRow:
    enc = appt.encounter
    summary = enc.summary if enc else None
    rx = appt.prescription
    return DoctorQueueRow(
        appointment_id=appt.id,
        appointment_ref=appt.appointment_ref,
        token_number=appt.token_number,
        date=appt.date,
        start_time=appt.start_time.strftime("%H:%M"),
        end_time=appt.end_time.strftime("%H:%M"),
        status=appt.status,
        intake_status=appt.intake_status,
        booking_channel=appt.booking_channel,
        reason=appt.reason,
        patient_id=appt.patient_id,
        patient_ref=appt.patient.patient_ref,
        patient_name=appt.patient.full_name,
        patient_age=appt.patient.age,
        patient_gender=appt.patient.gender,
        preferred_language=appt.patient.preferred_language,
        encounter_id=enc.id if enc else None,
        encounter_ref=enc.encounter_ref if enc else None,
        intake_channel=enc.intake_channel if enc else None,
        encounter_status=enc.status if enc else None,
        has_red_flags=bool(enc.has_red_flags) if enc else False,
        summary_id=summary.id if summary else None,
        summary_status=summary.status if summary else None,
        generation_source=summary.generation_source if summary else None,
        chief_complaint_preview=_extract_cc_preview(summary.structured_data) if summary else None,
        summary_delivered_at=summary.created_at if summary else None,
        prescription_id=rx.id if rx else None,
        prescription_status=rx.status if rx else None,
        vitals=VitalsOut.model_validate(appt.vitals) if getattr(appt, "vitals", None) else None,
    )


def get_doctor_consultation_queue(
    db: Session,
    doctor: DoctorProfile,
    target_date: Optional[date] = None,
    status_filter: Optional[str] = None,
    intake_status: Optional[str] = None,
    has_red_flags: Optional[bool] = None,
    search: Optional[str] = None,
) -> List[DoctorQueueRow]:
    query = db.query(Appointment).filter(Appointment.doctor_id == doctor.id)

    if target_date is not None:
        query = query.filter(Appointment.date == target_date)
    if status_filter:
        query = query.filter(Appointment.status == status_filter)
    if intake_status:
        query = query.filter(Appointment.intake_status == intake_status)
    if has_red_flags is True:
        query = query.filter(Appointment.encounter.has(Encounter.has_red_flags.is_(True)))
    elif has_red_flags is False:
        query = query.filter(~Appointment.encounter.has(Encounter.has_red_flags.is_(True)))
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(
            Appointment.appointment_ref.ilike(term)
            | Appointment.token_number.ilike(term)
            | Appointment.patient.has(Patient.patient_ref.ilike(term))
            | Appointment.patient.has(Patient.full_name.ilike(term))
        )

    rows = query.order_by(Appointment.date.desc(), Appointment.start_time.asc()).limit(100).all()
    return [serialize_doctor_queue_row(a) for a in rows]


def start_doctor_consultation(
    db: Session,
    doctor: DoctorProfile,
    appointment_id: int,
    acting_user: User,
    client_ip: str = "unknown",
) -> DoctorQueueRow:
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found.")
    if appt.doctor_id != doctor.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Appointment belongs to another doctor.")
    if appt.status == AppointmentStatus.CANCELLED.value:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot start consultation for cancelled appointment.")

    if appt.status == AppointmentStatus.CONFIRMED.value:
        appt.status = AppointmentStatus.IN_CONSULTATION.value
        db.commit()
        db.refresh(appt)
        log_audit_event(
            db=db,
            event_type="consultation_started",
            actor=acting_user.role,
            user_id=acting_user.id,
            patient_id=appt.patient_id,
            encounter_id=appt.encounter.id if appt.encounter else None,
            ip_address=client_ip,
            description=f"Doctor started consultation for {appt.appointment_ref}",
            metadata={"appointment_id": appt.id},
        )
    return serialize_doctor_queue_row(appt)


def get_appointment_vitals(
    db: Session,
    appointment_id: int,
    current_user: User,
) -> Optional[VitalsOut]:
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found.")

    if current_user.role == UserRole.PATIENT.value:
        if not current_user.patient_profile or appt.patient_id != current_user.patient_profile.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot view another patient's vitals.")
    elif current_user.role == UserRole.DOCTOR.value:
        if not current_user.doctor_profile or appt.doctor_id != current_user.doctor_profile.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Appointment belongs to another doctor.")

    if not appt.vitals:
        return None
    return VitalsOut.model_validate(appt.vitals)


def upsert_appointment_vitals(
    db: Session,
    appointment_id: int,
    vitals_in: VitalsIn,
    current_user: User,
    client_ip: str = "unknown",
) -> VitalsOut:
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found.")

    if current_user.role == UserRole.DOCTOR.value:
        if (
            not current_user.doctor_profile
            or not current_user.doctor_profile.is_approved
            or appt.doctor_id != current_user.doctor_profile.id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the assigned approved doctor or reception triage staff may record vitals.",
            )
    elif current_user.role not in (UserRole.RECEPTION.value, UserRole.SUPERADMIN.value):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Role is not authorized to record clinical vitals.",
        )

    if appt.status == AppointmentStatus.CANCELLED.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot record vitals for a cancelled appointment.",
        )

    vitals = appt.vitals
    if vitals is None:
        vitals = AppointmentVitals(
            appointment_id=appt.id,
            recorded_by_user_id=current_user.id,
            recorded_by_name=current_user.full_name,
        )
        db.add(vitals)
    else:
        vitals.recorded_by_user_id = current_user.id
        vitals.recorded_by_name = current_user.full_name

    for field_name in (
        "systolic_bp",
        "diastolic_bp",
        "pulse_bpm",
        "temperature_f",
        "spo2_pct",
        "weight_kg",
        "height_cm",
        "respiratory_rate",
        "clinical_note",
    ):
        val = getattr(vitals_in, field_name)
        setattr(vitals, field_name, val.strip() if isinstance(val, str) and val.strip() else (None if isinstance(val, str) else val))

    db.commit()
    db.refresh(vitals)

    log_audit_event(
        db=db,
        event_type="appointment_vitals_recorded",
        actor=current_user.role,
        user_id=current_user.id,
        patient_id=appt.patient_id,
        encounter_id=appt.encounter.id if appt.encounter else None,
        ip_address=client_ip,
        description=f"Recorded OPD vitals for {appt.appointment_ref}",
        metadata={"appointment_id": appt.id, "vitals_id": vitals.id},
    )
    return VitalsOut.model_validate(vitals)


def complete_doctor_consultation(
    db: Session,
    doctor: DoctorProfile,
    appointment_id: int,
    acting_user: User,
    client_ip: str = "unknown",
) -> DoctorQueueRow:
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found.")
    if appt.doctor_id != doctor.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Appointment belongs to another doctor.")
    if appt.status == AppointmentStatus.CANCELLED.value:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot complete a cancelled appointment.")

    if appt.status != AppointmentStatus.COMPLETED.value:
        appt.status = AppointmentStatus.COMPLETED.value
        db.commit()
        db.refresh(appt)
        log_audit_event(
            db=db,
            event_type="consultation_completed",
            actor=acting_user.role,
            user_id=acting_user.id,
            patient_id=appt.patient_id,
            encounter_id=appt.encounter.id if appt.encounter else None,
            ip_address=client_ip,
            description=f"Doctor marked consultation complete for {appt.appointment_ref}",
            metadata={"appointment_id": appt.id},
        )
    return serialize_doctor_queue_row(appt)


def get_appointment_vitals(
    db: Session,
    appointment_id: int,
    current_user: User,
) -> Optional[VitalsOut]:
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found.")

    if current_user.role == UserRole.PATIENT.value:
        if not current_user.patient_profile or appt.patient_id != current_user.patient_profile.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot view another patient's vitals.")
    elif current_user.role == UserRole.DOCTOR.value:
        if not current_user.doctor_profile or appt.doctor_id != current_user.doctor_profile.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Appointment belongs to another doctor.")

    if not appt.vitals:
        return None
    return VitalsOut.model_validate(appt.vitals)


def upsert_appointment_vitals(
    db: Session,
    appointment_id: int,
    vitals_in: VitalsIn,
    current_user: User,
    client_ip: str = "unknown",
) -> VitalsOut:
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found.")

    if current_user.role == UserRole.DOCTOR.value:
        if (
            not current_user.doctor_profile
            or not current_user.doctor_profile.is_approved
            or appt.doctor_id != current_user.doctor_profile.id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the assigned approved doctor or reception triage staff may record vitals.",
            )
    elif current_user.role not in (UserRole.RECEPTION.value, UserRole.SUPERADMIN.value):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Role is not authorized to record clinical vitals.",
        )

    if appt.status == AppointmentStatus.CANCELLED.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot record vitals for a cancelled appointment.",
        )

    vitals = appt.vitals
    if vitals is None:
        vitals = AppointmentVitals(
            appointment_id=appt.id,
            recorded_by_user_id=current_user.id,
            recorded_by_name=current_user.full_name,
        )
        db.add(vitals)
    else:
        vitals.recorded_by_user_id = current_user.id
        vitals.recorded_by_name = current_user.full_name

    for field_name in (
        "systolic_bp",
        "diastolic_bp",
        "pulse_bpm",
        "temperature_f",
        "spo2_pct",
        "weight_kg",
        "height_cm",
        "respiratory_rate",
        "clinical_note",
    ):
        val = getattr(vitals_in, field_name)
        setattr(vitals, field_name, val.strip() if isinstance(val, str) and val.strip() else (None if isinstance(val, str) else val))

    db.commit()
    db.refresh(vitals)

    log_audit_event(
        db=db,
        event_type="appointment_vitals_recorded",
        actor=current_user.role,
        user_id=current_user.id,
        patient_id=appt.patient_id,
        encounter_id=appt.encounter.id if appt.encounter else None,
        ip_address=client_ip,
        description=f"Recorded OPD vitals for {appt.appointment_ref}",
        metadata={"appointment_id": appt.id, "vitals_id": vitals.id},
    )
    return VitalsOut.model_validate(vitals)
