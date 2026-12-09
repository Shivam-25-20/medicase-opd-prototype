from datetime import datetime, timezone
from typing import Optional, List
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from backend.app.models.consent import Consent
from backend.app.models.patient import Patient
from backend.app.schemas.consent import ConsentCreate
from backend.app.core.audit import log_audit_event


def record_consent(db: Session, consent_in: ConsentCreate) -> Consent:
    patient = db.query(Patient).filter(Patient.id == consent_in.patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient ID {consent_in.patient_id} not found"
        )

    db_consent = Consent(
        patient_id=consent_in.patient_id,
        encounter_id=consent_in.encounter_id,
        consent_type=consent_in.consent_type,
        status="granted",
        language=consent_in.language,
        consent_text=consent_in.consent_text
    )
    db.add(db_consent)
    db.commit()
    db.refresh(db_consent)

    log_audit_event(
        db=db,
        event_type="consent_granted",
        actor="patient",
        encounter_id=consent_in.encounter_id,
        patient_id=consent_in.patient_id,
        description=f"Consent '{consent_in.consent_type}' granted by patient in {consent_in.language}",
        metadata={"consent_id": db_consent.id, "consent_type": consent_in.consent_type}
    )
    return db_consent


def withdraw_consent(db: Session, consent_id: int, withdrawal_reason: Optional[str] = None) -> Consent:
    consent = db.query(Consent).filter(Consent.id == consent_id).first()
    if not consent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Consent record {consent_id} not found"
        )

    consent.status = "withdrawn"
    consent.withdrawn_at = datetime.now(timezone.utc)
    consent.withdrawal_reason = withdrawal_reason or "Withdrawn by patient at kiosk interface"
    db.commit()
    db.refresh(consent)

    log_audit_event(
        db=db,
        event_type="consent_withdrawn",
        actor="patient",
        encounter_id=consent.encounter_id,
        patient_id=consent.patient_id,
        description=f"Consent '{consent.consent_type}' withdrawn",
        metadata={"consent_id": consent.id, "reason": withdrawal_reason}
    )
    return consent


def get_active_consent(db: Session, patient_id: int, consent_type: str = "intake_and_history") -> Optional[Consent]:
    return (
        db.query(Consent)
        .filter(
            Consent.patient_id == patient_id,
            Consent.consent_type == consent_type,
            Consent.status == "granted"
        )
        .order_by(Consent.id.desc())
        .first()
    )


def list_patient_consents(db: Session, patient_id: int) -> List[Consent]:
    return (
        db.query(Consent)
        .filter(Consent.patient_id == patient_id)
        .order_by(Consent.id.desc())
        .all()
    )

