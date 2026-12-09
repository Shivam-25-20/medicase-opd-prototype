from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from backend.app.api.deps import (
    bearer_scheme,
    enforce_create_encounter_scope,
    enforce_encounter_scope_if_present,
    enforce_list_encounters_scope_if_present,
)
from backend.app.db.database import get_db
from backend.app.schemas.common import APIResponse, PaginatedResponse
from backend.app.schemas.encounter import (
    EncounterCreate,
    EncounterUpdate,
    EncounterResponse,
    EncounterDetailResponse,
)
from backend.app.services.encounter_service import (
    create_encounter,
    get_encounter,
    list_encounters,
    update_encounter,
    complete_encounter,
)
from backend.app.services.consent_service import get_active_consent

router = APIRouter()


@router.post("", response_model=APIResponse[EncounterResponse], status_code=status.HTTP_201_CREATED)
def start_encounter(
    encounter_in: EncounterCreate,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    enforce_create_encounter_scope(db, encounter_in.patient_id, credentials)
    encounter = create_encounter(db, encounter_in)
    return APIResponse(
        success=True,
        message=f"Encounter {encounter.encounter_ref} created",
        data=EncounterResponse.model_validate(encounter)
    )


@router.get("", response_model=APIResponse[PaginatedResponse[EncounterResponse]])
def get_encounters_list(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    patient_id: Optional[int] = Query(default=None),
    language: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    has_red_flags: Optional[bool] = Query(default=None),
    search: Optional[str] = Query(default=None),
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db)
):
    scoped_patient_id, scoped_doctor_id = enforce_list_encounters_scope_if_present(
        db, credentials, patient_id
    )
    skip = (page - 1) * page_size
    encounters, total = list_encounters(
        db=db,
        skip=skip,
        limit=page_size,
        patient_id=scoped_patient_id,
        doctor_id=scoped_doctor_id,
        language=language,
        status_filter=status_filter,
        has_red_flags=has_red_flags,
        search_ref=search
    )
    total_pages = (total + page_size - 1) // page_size if total > 0 else 1

    return APIResponse(
        success=True,
        message="Encounters retrieved successfully",
        data=PaginatedResponse(
            items=[EncounterResponse.model_validate(e) for e in encounters],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages
        )
    )


@router.get("/{encounter_id}", response_model=APIResponse[EncounterDetailResponse])
def get_encounter_details(
    encounter_id: int,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    enforce_encounter_scope_if_present(db, encounter_id, credentials)
    enc = get_encounter(db, encounter_id)
    consent = get_active_consent(db, enc.patient_id, consent_type="intake_and_history")
    appt = enc.appointment

    detail = EncounterDetailResponse(
        id=enc.id,
        encounter_ref=enc.encounter_ref,
        patient_id=enc.patient_id,
        appointment_id=enc.appointment_id,
        intake_channel=enc.intake_channel,
        language=enc.language,
        status=enc.status,
        has_red_flags=enc.has_red_flags,
        red_flag_details=enc.red_flag_details,
        started_at=enc.started_at,
        completed_at=enc.completed_at,
        duration_seconds=enc.duration_seconds,
        created_at=enc.created_at,
        updated_at=enc.updated_at,
        patient=enc.patient,
        answers_count=len(enc.answers) if enc.answers else 0,
        documents_count=len(enc.documents) if enc.documents else 0,
        summary_status=enc.summary.status if enc.summary else None,
        has_active_consent=bool(consent),
        appointment_ref=appt.appointment_ref if appt else None,
        token_number=appt.token_number if appt else None,
        doctor_name=appt.doctor.user.full_name if appt and appt.doctor else None,
        specialty_name=appt.doctor.specialty.name if appt and appt.doctor and appt.doctor.specialty else None,
        room_number=appt.doctor.room_number if appt and appt.doctor else None,
        intake_status=appt.intake_status if appt else None,
    )
    return APIResponse(
        success=True,
        message="Encounter details retrieved",
        data=detail
    )


@router.put("/{encounter_id}", response_model=APIResponse[EncounterResponse])
def update_encounter_details(
    encounter_id: int,
    encounter_update: EncounterUpdate,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    enforce_encounter_scope_if_present(db, encounter_id, credentials)
    enc = update_encounter(db, encounter_id, encounter_update)
    return APIResponse(
        success=True,
        message="Encounter updated",
        data=EncounterResponse.model_validate(enc)
    )


@router.post("/{encounter_id}/complete", response_model=APIResponse[EncounterResponse])
def complete_encounter_endpoint(
    encounter_id: int,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    enforce_encounter_scope_if_present(db, encounter_id, credentials)
    enc = complete_encounter(db, encounter_id)
    return APIResponse(
        success=True,
        message=f"Encounter {enc.encounter_ref} marked completed",
        data=EncounterResponse.model_validate(enc)
    )

