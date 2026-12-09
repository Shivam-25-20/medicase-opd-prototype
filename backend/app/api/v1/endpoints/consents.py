from typing import List
from fastapi import APIRouter, Depends, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from backend.app.api.deps import bearer_scheme, enforce_encounter_scope_if_present, enforce_patient_scope_if_present
from backend.app.db.database import get_db
from backend.app.models.consent import Consent
from backend.app.schemas.common import APIResponse
from backend.app.schemas.consent import (
    ConsentCreate,
    ConsentWithdraw,
    ConsentResponse,
    CONSENT_TEMPLATES,
)
from backend.app.services.consent_service import (
    record_consent,
    withdraw_consent,
    list_patient_consents,
)

router = APIRouter()


@router.post("", response_model=APIResponse[ConsentResponse], status_code=status.HTTP_201_CREATED)
def grant_consent(
    consent_in: ConsentCreate,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    enforce_patient_scope_if_present(db, consent_in.patient_id, credentials)
    if consent_in.encounter_id:
        enforce_encounter_scope_if_present(db, consent_in.encounter_id, credentials)
    consent = record_consent(db, consent_in)
    return APIResponse(
        success=True,
        message="Consent granted and logged in audit trail",
        data=ConsentResponse.model_validate(consent)
    )


@router.get("/patient/{patient_id}", response_model=APIResponse[List[ConsentResponse]])
def get_consents_for_patient(
    patient_id: int,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    enforce_patient_scope_if_present(db, patient_id, credentials)
    consents = list_patient_consents(db, patient_id)
    return APIResponse(
        success=True,
        message="Patient consents retrieved",
        data=[ConsentResponse.model_validate(c) for c in consents]
    )


@router.post("/{consent_id}/withdraw", response_model=APIResponse[ConsentResponse])
def withdraw_consent_endpoint(
    consent_id: int,
    withdraw_in: ConsentWithdraw,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db)
):
    existing = db.query(Consent).filter(Consent.id == consent_id).first()
    target_patient_id = existing.patient_id if existing else -1
    enforce_patient_scope_if_present(db, target_patient_id, credentials)
    consent = withdraw_consent(db, consent_id, withdraw_in.withdrawal_reason)
    return APIResponse(
        success=True,
        message="Consent withdrawn. Further clinical processing blocked until new consent is granted.",
        data=ConsentResponse.model_validate(consent)
    )


@router.get("/templates/{language}", response_model=APIResponse[dict])
def get_consent_templates(language: str = "en"):
    templates = CONSENT_TEMPLATES.get(language, CONSENT_TEMPLATES["en"])
    return APIResponse(
        success=True,
        message=f"Consent templates for language '{language}'",
        data=templates
    )

