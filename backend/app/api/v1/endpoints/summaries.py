import json
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from backend.app.api.deps import (
    bearer_scheme,
    enforce_encounter_scope_if_present,
    enforce_review_actor_if_present,
)
from backend.app.db.database import get_db
from backend.app.schemas.common import APIResponse
from backend.app.schemas.summary import (
    ClinicalSummaryResponse,
    SummaryReviewRequest,
    ClinicalSummarySchema,
    SummaryRevisionResponse,
)
from backend.app.services.summary_service import (
    generate_or_get_summary,
    review_or_amend_summary,
)

router = APIRouter()


def format_summary_response(summary) -> ClinicalSummaryResponse:
    parsed_structured = json.loads(summary.structured_data)
    structured_obj = ClinicalSummarySchema.model_validate(parsed_structured)

    revisions_list = [
        SummaryRevisionResponse(
            id=r.id,
            revision_number=r.revision_number,
            previous_status=r.previous_status,
            new_status=r.new_status,
            change_summary=r.change_summary,
            edited_by=r.edited_by,
            created_at=r.created_at
        )
        for r in summary.revisions
    ]

    return ClinicalSummaryResponse(
        id=summary.id,
        encounter_id=summary.encounter_id,
        patient_ref=summary.patient_ref,
        encounter_ref=summary.encounter_ref,
        status=summary.status,
        generation_source=summary.generation_source,
        structured_data=structured_obj,
        clinician_notes=summary.clinician_notes,
        reviewed_by=summary.reviewed_by,
        reviewed_at=summary.reviewed_at,
        created_at=summary.created_at,
        updated_at=summary.updated_at,
        revisions=revisions_list
    )


@router.post("/encounters/{encounter_id}/generate", response_model=APIResponse[ClinicalSummaryResponse])
def generate_summary_endpoint(
    encounter_id: int,
    force: bool = Query(default=False),
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db)
):
    enforce_encounter_scope_if_present(db, encounter_id, credentials)
    summary = generate_or_get_summary(db=db, encounter_id=encounter_id, force_regenerate=force)
    return APIResponse(
        success=True,
        message=f"Clinical summary generated ({summary.generation_source})",
        data=format_summary_response(summary)
    )


@router.get("/encounters/{encounter_id}", response_model=APIResponse[ClinicalSummaryResponse])
def get_summary_endpoint(
    encounter_id: int,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    enforce_encounter_scope_if_present(db, encounter_id, credentials)
    summary = generate_or_get_summary(db=db, encounter_id=encounter_id, force_regenerate=False)
    return APIResponse(
        success=True,
        message="Clinical summary retrieved",
        data=format_summary_response(summary)
    )


@router.post("/encounters/{encounter_id}/review", response_model=APIResponse[ClinicalSummaryResponse])
def review_summary_endpoint(
    encounter_id: int,
    review_req: SummaryReviewRequest,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db)
):
    enforce_review_actor_if_present(db, encounter_id, credentials)
    summary = review_or_amend_summary(db=db, encounter_id=encounter_id, review_req=review_req)
    return APIResponse(
        success=True,
        message=f"Summary updated to status '{summary.status}' with revision recorded",
        data=format_summary_response(summary)
    )

