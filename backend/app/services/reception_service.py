from datetime import date, datetime, timedelta, timezone
from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.app.config import settings
from backend.app.core.audit import log_audit_event
from backend.app.core.security import (
    generate_kiosk_code,
    hash_kiosk_code,
    hash_password,
    mask_kiosk_code,
)
from backend.app.models.appointment import Appointment, BookingChannel, KioskVisitCode
from backend.app.models.patient import Patient
from backend.app.models.user import User, UserRole
from backend.app.schemas.reception import (
    KioskVisitCodeIssueOut,
    ReceptionAppointmentCreateRequest,
    ReceptionQueueRow,
    WalkInPatientCreateRequest,
    WalkInPatientOut,
)
from backend.app.services.appointment_service import book_appointment_slot
from backend.app.services.patient_service import generate_synthetic_patient_ref


def search_patients_for_reception(db: Session, query_str: Optional[str] = None) -> List[WalkInPatientOut]:
    query = db.query(Patient)
    if query_str and query_str.strip():
        term = f"%{query_str.strip()}%"
        query = query.filter(
            Patient.patient_ref.ilike(term)
            | Patient.full_name.ilike(term)
            | Patient.contact_phone.ilike(term)
        )
    patients = query.order_by(Patient.id.desc()).limit(30).all()
    return [
        WalkInPatientOut(
            patient_id=p.id,
            user_id=p.user_id or 0,
            patient_ref=p.patient_ref,
            full_name=p.full_name,
            age=p.age,
            gender=p.gender,
            preferred_language=p.preferred_language,
            contact_phone=p.contact_phone,
            email=p.user.email if p.user else f"{p.patient_ref.lower()}@medicare.demo",
        )
        for p in patients
    ]


def register_walkin_patient(
    db: Session,
    req: WalkInPatientCreateRequest,
    reception_user: User,
    client_ip: str = "unknown",
) -> WalkInPatientOut:
    patient_ref = generate_synthetic_patient_ref(db)
    email = (
        req.email.strip().lower()
        if req.email
        else f"walkin.{patient_ref.lower()}@medicare.demo"
    )
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A patient account with this email already exists. Search existing patients instead.",
        )

    user = User(
        email=email,
        password_hash=hash_password(req.temporary_password),
        full_name=req.full_name.strip(),
        role=UserRole.PATIENT.value,
        is_active=True,
        must_change_password=True,
        created_by_id=reception_user.id,
    )
    db.add(user)
    db.flush()

    patient = Patient(
        user_id=user.id,
        patient_ref=patient_ref,
        full_name=req.full_name.strip(),
        age=req.age,
        gender=req.gender,
        preferred_language=req.preferred_language,
        blood_group=req.blood_group,
        contact_phone=req.contact_phone,
        is_synthetic=True,
    )
    db.add(patient)
    db.commit()
    db.refresh(patient)

    log_audit_event(
        db=db,
        event_type="reception_walkin_registered",
        actor=reception_user.role,
        user_id=reception_user.id,
        patient_id=patient.id,
        ip_address=client_ip,
        description=f"Reception registered walk-in synthetic patient {patient.patient_ref}",
    )

    return WalkInPatientOut(
        patient_id=patient.id,
        user_id=user.id,
        patient_ref=patient.patient_ref,
        full_name=patient.full_name,
        age=patient.age,
        gender=patient.gender,
        preferred_language=patient.preferred_language,
        contact_phone=patient.contact_phone,
        email=user.email,
    )


def issue_kiosk_code_for_appointment(
    db: Session,
    appointment_id: int,
    reception_user: User,
    client_ip: str = "unknown",
) -> KioskVisitCodeIssueOut:
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found.")
    if appt.status == "cancelled":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot issue kiosk code for a cancelled appointment.",
        )

    # Revoke prior unredeemed codes for this appointment so only one active code exists
    prior_codes = (
        db.query(KioskVisitCode)
        .filter(
            KioskVisitCode.appointment_id == appt.id,
            KioskVisitCode.redeemed_at.is_(None),
            KioskVisitCode.is_revoked.is_(False),
        )
        .all()
    )
    for pc in prior_codes:
        pc.is_revoked = True

    raw_code = generate_kiosk_code()
    code_hash = hash_kiosk_code(raw_code)
    hint = mask_kiosk_code(raw_code)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.KIOSK_CODE_TTL_MINUTES)

    visit_code = KioskVisitCode(
        appointment_id=appt.id,
        code_hash=code_hash,
        code_hint=hint,
        issued_by_user_id=reception_user.id,
        expires_at=expires_at,
        is_revoked=False,
    )
    db.add(visit_code)
    db.commit()
    db.refresh(visit_code)

    log_audit_event(
        db=db,
        event_type="reception_kiosk_code_issued",
        actor=reception_user.role,
        user_id=reception_user.id,
        patient_id=appt.patient_id,
        ip_address=client_ip,
        description=f"Issued single-use kiosk check-in code ({hint}) for {appt.appointment_ref}",
        metadata={"appointment_id": appt.id, "code_id": visit_code.id},
    )

    return KioskVisitCodeIssueOut(
        code_id=visit_code.id,
        appointment_id=appt.id,
        appointment_ref=appt.appointment_ref,
        token_number=appt.token_number,
        kiosk_code=raw_code,
        code_hint=hint,
        patient_ref=appt.patient.patient_ref,
        patient_name=appt.patient.full_name,
        doctor_name=appt.doctor.user.full_name,
        room_number=appt.doctor.room_number,
        date=appt.date,
        start_time=appt.start_time.strftime("%H:%M"),
        expires_at=expires_at,
    )


def revoke_kiosk_code(
    db: Session,
    code_id: int,
    reception_user: User,
    client_ip: str = "unknown",
) -> None:
    vc = db.query(KioskVisitCode).filter(KioskVisitCode.id == code_id).first()
    if not vc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kiosk code not found.")
    vc.is_revoked = True
    db.commit()

    log_audit_event(
        db=db,
        event_type="reception_kiosk_code_revoked",
        actor=reception_user.role,
        user_id=reception_user.id,
        ip_address=client_ip,
        description=f"Revoked kiosk code {vc.code_hint}",
        metadata={"code_id": vc.id},
    )


def create_reception_appointment(
    db: Session,
    req: ReceptionAppointmentCreateRequest,
    reception_user: User,
    client_ip: str = "unknown",
) -> dict:
    patient = db.query(Patient).filter(Patient.id == req.patient_id).first()
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found.")

    appt = book_appointment_slot(
        db=db,
        patient=patient,
        doctor_id=req.doctor_id,
        target_date=req.date,
        start_time_str=req.start_time,
        reason=req.reason or "",
        booking_channel=BookingChannel.RECEPTION.value,
        booked_by_user=reception_user,
        client_ip=client_ip,
    )

    kiosk_issue = None
    if req.issue_kiosk_code:
        kiosk_issue = issue_kiosk_code_for_appointment(
            db=db,
            appointment_id=appt.id,
            reception_user=reception_user,
            client_ip=client_ip,
        )

    return {"appointment_id": appt.id, "kiosk_code_slip": kiosk_issue}


def list_reception_queue(db: Session, target_date: Optional[date] = None) -> List[ReceptionQueueRow]:
    query = db.query(Appointment)
    if target_date:
        query = query.filter(Appointment.date == target_date)
    appts = query.order_by(Appointment.date.desc(), Appointment.start_time.asc()).limit(100).all()

    now_utc = datetime.now(timezone.utc)
    rows: List[ReceptionQueueRow] = []
    for a in appts:
        active_code = None
        for vc in a.kiosk_codes:
            exp = vc.expires_at
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            if not vc.is_revoked and vc.redeemed_at is None and exp > now_utc:
                active_code = vc
                break

        rows.append(
            ReceptionQueueRow(
                appointment_id=a.id,
                appointment_ref=a.appointment_ref,
                token_number=a.token_number,
                patient_id=a.patient_id,
                patient_ref=a.patient.patient_ref,
                patient_name=a.patient.full_name,
                doctor_id=a.doctor_id,
                doctor_name=a.doctor.user.full_name,
                specialty_name=a.doctor.specialty.name if a.doctor.specialty else None,
                room_number=a.doctor.room_number,
                booking_channel=a.booking_channel,
                date=a.date,
                start_time=a.start_time.strftime("%H:%M"),
                end_time=a.end_time.strftime("%H:%M"),
                status=a.status,
                intake_status=a.intake_status,
                active_kiosk_code_id=active_code.id if active_code else None,
                active_kiosk_code_hint=active_code.code_hint if active_code else None,
                prescription_id=a.prescription.id if a.prescription else None,
                prescription_status=a.prescription.status if a.prescription else None,
                has_red_flags=bool(a.encounter.has_red_flags) if a.encounter else False,
            )
        )
    return rows
