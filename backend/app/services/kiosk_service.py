from datetime import datetime, timezone
from typing import Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.app.core.audit import log_audit_event
from backend.app.core.security import create_kiosk_session_token, hash_kiosk_code
from backend.app.models.appointment import (
    Appointment,
    AppointmentStatus,
    IntakeStatus,
    KioskVisitCode,
)
from backend.app.models.encounter import Encounter
from backend.app.models.user import User
from backend.app.schemas.encounter import EncounterCreate
from backend.app.schemas.kiosk import IntakeSessionOut, KioskRedeemRequest
from backend.app.schemas.patient import PatientCreate
from backend.app.services.consent_service import get_active_consent
from backend.app.services.encounter_service import create_encounter, generate_encounter_ref
from backend.app.services.patient_service import create_patient


def _serialize_intake_session(
    db: Session,
    appt: Optional[Appointment],
    enc: Encounter,
    session_mode: str,
    kiosk_token: Optional[str] = None,
) -> IntakeSessionOut:
    patient = appt.patient if appt else enc.patient
    has_consent = bool(get_active_consent(db, enc.patient_id, consent_type="intake_and_history"))
    return IntakeSessionOut(
        session_mode=session_mode,
        kiosk_token=kiosk_token,
        appointment_id=appt.id if appt else None,
        appointment_ref=appt.appointment_ref if appt else None,
        token_number=appt.token_number if appt else None,
        encounter_id=enc.id,
        encounter_ref=enc.encounter_ref,
        intake_channel=enc.intake_channel,
        intake_status=appt.intake_status if appt else ("summary_ready" if enc.summary else "in_progress"),
        patient_id=enc.patient_id,
        patient_ref=patient.patient_ref,
        patient_name=patient.full_name,
        doctor_name=appt.doctor.user.full_name if appt and appt.doctor else None,
        specialty_name=appt.doctor.specialty.name if appt and appt.doctor and appt.doctor.specialty else None,
        room_number=appt.doctor.room_number if appt and appt.doctor else None,
        date=appt.date if appt else None,
        start_time=appt.start_time.strftime("%H:%M") if appt else None,
        language=enc.language,
        has_active_consent=has_consent,
        summary_ready=bool(enc.summary),
    )


def start_standalone_kiosk_session(
    db: Session,
    patient_in: PatientCreate,
    client_ip: str = "unknown",
) -> IntakeSessionOut:
    """Create a synthetic demo walk-in patient, standalone encounter, and scoped kiosk JWT."""
    patient = create_patient(db, patient_in)
    enc = create_encounter(
        db,
        EncounterCreate(
            patient_id=patient.id,
            language=patient.preferred_language,
            intake_channel="kiosk_machine",
        ),
    )
    kiosk_token = create_kiosk_session_token(
        appointment_id=0,
        patient_id=patient.id,
        encounter_id=enc.id,
    )
    log_audit_event(
        db=db,
        event_type="kiosk_standalone_started",
        actor="kiosk_machine",
        encounter_id=enc.id,
        patient_id=patient.id,
        ip_address=client_ip,
        description=f"Standalone kiosk demo session started for {patient.patient_ref}",
    )
    return _serialize_intake_session(
        db=db,
        appt=None,
        enc=enc,
        session_mode="kiosk_standalone",
        kiosk_token=kiosk_token,
    )


def _ensure_appointment_encounter(
    db: Session,
    appt: Appointment,
    intake_channel: str,
    language: str,
    actor: str,
    user_id: Optional[int],
    client_ip: str,
) -> Encounter:
    if appt.encounter:
        enc = appt.encounter
        changed = False
        if enc.status == "in_progress" and language in ("en", "hi") and enc.language != language:
            enc.language = language
            changed = True
        if appt.intake_status == IntakeStatus.PENDING.value:
            appt.intake_status = IntakeStatus.IN_PROGRESS.value
            changed = True
        if changed:
            db.commit()
            db.refresh(enc)
        return enc

    enc = Encounter(
        encounter_ref=generate_encounter_ref(db),
        patient_id=appt.patient_id,
        appointment_id=appt.id,
        intake_channel=intake_channel,
        language=language,
        status="in_progress",
        has_red_flags=False,
        red_flag_details=None,
        started_at=datetime.now(timezone.utc),
    )
    if appt.intake_status == IntakeStatus.PENDING.value:
        appt.intake_status = IntakeStatus.IN_PROGRESS.value
    db.add(enc)
    db.commit()
    db.refresh(enc)

    log_audit_event(
        db=db,
        event_type="encounter_started",
        actor=actor,
        user_id=user_id,
        encounter_id=enc.id,
        patient_id=appt.patient_id,
        ip_address=client_ip,
        description=f"Encounter {enc.encounter_ref} started via {intake_channel} for {appt.appointment_ref}",
        metadata={"appointment_id": appt.id, "intake_channel": intake_channel, "language": language},
    )
    return enc


def start_online_appointment_intake(
    db: Session,
    appointment_id: int,
    current_user: User,
    preferred_language: Optional[str] = None,
    client_ip: str = "unknown",
) -> IntakeSessionOut:
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found.")

    if not current_user.patient_profile or appt.patient_id != current_user.patient_profile.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to access this appointment's intake.",
        )

    if appt.status == AppointmentStatus.CANCELLED.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot start clinical intake for a cancelled appointment.",
        )

    if appt.status == AppointmentStatus.COMPLETED.value and not appt.encounter:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Appointment is already completed without a prior intake session.",
        )

    lang = preferred_language if preferred_language in ("en", "hi") else (appt.patient.preferred_language or "en")
    enc = _ensure_appointment_encounter(
        db=db,
        appt=appt,
        intake_channel="online",
        language=lang,
        actor=current_user.role,
        user_id=current_user.id,
        client_ip=client_ip,
    )
    return _serialize_intake_session(db, appt, enc, session_mode="online_patient", kiosk_token=None)


def redeem_kiosk_code(
    db: Session,
    req: KioskRedeemRequest,
    client_ip: str = "unknown",
) -> IntakeSessionOut:
    code_hash = hash_kiosk_code(req.code)
    vc = db.query(KioskVisitCode).filter(KioskVisitCode.code_hash == code_hash).first()
    if not vc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid kiosk check-in code. Please check your slip or alert Hospital Reception.",
        )

    if vc.is_revoked:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This kiosk check-in code has been revoked by Reception.",
        )

    if vc.redeemed_at is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This single-use kiosk check-in code has already been used.",
        )

    now_utc = datetime.now(timezone.utc)
    exp = vc.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp <= now_utc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="This kiosk check-in code has expired. Please request a fresh slip from Reception.",
        )

    appt = vc.appointment
    if not appt or appt.status in (AppointmentStatus.CANCELLED.value, AppointmentStatus.COMPLETED.value):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Associated appointment is cancelled or completed and cannot accept kiosk check-in.",
        )

    # Consume single-use code atomically
    vc.redeemed_at = now_utc
    enc = _ensure_appointment_encounter(
        db=db,
        appt=appt,
        intake_channel="kiosk_machine",
        language=req.language,
        actor="kiosk_machine",
        user_id=None,
        client_ip=client_ip,
    )
    db.commit()
    db.refresh(enc)
    db.refresh(appt)

    kiosk_token = create_kiosk_session_token(
        appointment_id=appt.id,
        patient_id=appt.patient_id,
        encounter_id=enc.id,
    )

    log_audit_event(
        db=db,
        event_type="kiosk_code_redeemed",
        actor="kiosk_machine",
        encounter_id=enc.id,
        patient_id=appt.patient_id,
        ip_address=client_ip,
        description=f"Single-use kiosk code ({vc.code_hint}) redeemed for {appt.appointment_ref}",
        metadata={"appointment_id": appt.id, "code_id": vc.id},
    )

    return _serialize_intake_session(
        db=db,
        appt=appt,
        enc=enc,
        session_mode="kiosk_code",
        kiosk_token=kiosk_token,
    )
