import json
import random
from datetime import datetime, timezone
from typing import Optional, List, Tuple
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from backend.app.models.appointment import Appointment
from backend.app.models.encounter import Encounter
from backend.app.models.patient import Patient
from backend.app.schemas.encounter import EncounterCreate, EncounterUpdate
from backend.app.core.audit import log_audit_event


def generate_encounter_ref(db: Session) -> str:
    """Generate a unique encounter reference (e.g. ENC-2026-0482)."""
    current_year = datetime.now().year
    for _ in range(50):
        candidate = f"ENC-{current_year}-{random.randint(1000, 9999)}"
        exists = db.query(Encounter).filter(Encounter.encounter_ref == candidate).first()
        if not exists:
            return candidate
    return f"ENC-{current_year}-{random.randint(10000, 99999)}"


def create_encounter(db: Session, encounter_in: EncounterCreate) -> Encounter:
    # Verify patient exists
    patient = db.query(Patient).filter(Patient.id == encounter_in.patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient ID {encounter_in.patient_id} not found"
        )

    ref = encounter_in.encounter_ref
    if not ref:
        ref = generate_encounter_ref(db)
    else:
        existing = db.query(Encounter).filter(Encounter.encounter_ref == ref).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Encounter reference '{ref}' already exists"
            )

    now = datetime.now(timezone.utc)
    db_encounter = Encounter(
        encounter_ref=ref,
        patient_id=encounter_in.patient_id,
        appointment_id=encounter_in.appointment_id,
        intake_channel=encounter_in.intake_channel,
        language=encounter_in.language,
        status="in_progress",
        has_red_flags=False,
        red_flag_details=None,
        started_at=now
    )
    db.add(db_encounter)
    db.commit()
    db.refresh(db_encounter)

    log_audit_event(
        db=db,
        event_type="encounter_started",
        actor="patient",
        encounter_id=db_encounter.id,
        patient_id=db_encounter.patient_id,
        description=f"Encounter {db_encounter.encounter_ref} started",
        metadata={"encounter_ref": db_encounter.encounter_ref, "language": db_encounter.language}
    )
    return db_encounter


def get_encounter(db: Session, encounter_id: int) -> Encounter:
    enc = db.query(Encounter).filter(Encounter.id == encounter_id).first()
    if not enc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Encounter with ID {encounter_id} not found"
        )
    return enc


def get_encounter_by_ref(db: Session, encounter_ref: str) -> Optional[Encounter]:
    return db.query(Encounter).filter(Encounter.encounter_ref == encounter_ref).first()


def list_encounters(
    db: Session,
    skip: int = 0,
    limit: int = 50,
    patient_id: Optional[int] = None,
    doctor_id: Optional[int] = None,
    language: Optional[str] = None,
    status_filter: Optional[str] = None,
    has_red_flags: Optional[bool] = None,
    search_ref: Optional[str] = None
) -> Tuple[List[Encounter], int]:
    query = db.query(Encounter)

    if patient_id is not None:
        query = query.filter(Encounter.patient_id == patient_id)
    if doctor_id is not None:
        query = query.filter(Encounter.appointment.has(Appointment.doctor_id == doctor_id))
    if language:
        query = query.filter(Encounter.language == language)
    if status_filter:
        query = query.filter(Encounter.status == status_filter)
    if has_red_flags is not None:
        query = query.filter(Encounter.has_red_flags == has_red_flags)
    if search_ref:
        query = query.filter(
            (Encounter.encounter_ref.ilike(f"%{search_ref}%")) |
            (Encounter.patient.has(Patient.patient_ref.ilike(f"%{search_ref}%"))) |
            (Encounter.patient.has(Patient.full_name.ilike(f"%{search_ref}%")))
        )

    total = query.count()
    encounters = query.order_by(Encounter.id.desc()).offset(skip).limit(limit).all()
    return encounters, total


def update_encounter(db: Session, encounter_id: int, encounter_update: EncounterUpdate) -> Encounter:
    enc = get_encounter(db, encounter_id)
    update_data = encounter_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(enc, key, value)
    db.commit()
    db.refresh(enc)
    return enc


def complete_encounter(db: Session, encounter_id: int) -> Encounter:
    enc = get_encounter(db, encounter_id)
    now = datetime.now(timezone.utc)
    enc.status = "completed"
    enc.completed_at = now
    
    # Calculate duration
    if enc.started_at:
        # SQLite might return naive or aware datetime
        st = enc.started_at
        if st.tzinfo is None:
            st = st.replace(tzinfo=timezone.utc)
        duration = int((now - st).total_seconds())
        enc.duration_seconds = max(duration, 30)  # at least 30s
    
    db.commit()
    db.refresh(enc)

    log_audit_event(
        db=db,
        event_type="encounter_completed",
        actor="patient",
        encounter_id=enc.id,
        patient_id=enc.patient_id,
        description=f"Encounter {enc.encounter_ref} marked completed",
        metadata={"duration_seconds": enc.duration_seconds}
    )

    # Auto-generate and deliver clinical summary draft to Doctor when active consent is present
    from backend.app.models.appointment import IntakeStatus
    from backend.app.services.consent_service import get_active_consent
    from backend.app.services.summary_service import generate_or_get_summary

    active_consent = get_active_consent(db, enc.patient_id, consent_type="intake_and_history")
    if active_consent and (enc.summary is None or enc.summary.status == "draft"):
        generate_or_get_summary(
            db=db,
            encounter_id=enc.id,
            force_regenerate=(enc.summary is not None),
        )
        db.refresh(enc)
    elif enc.appointment and enc.summary is not None:
        if enc.appointment.intake_status != IntakeStatus.SUMMARY_READY.value:
            enc.appointment.intake_status = IntakeStatus.SUMMARY_READY.value
            db.commit()
            db.refresh(enc)

    return enc

