"""Nurse triage, vital signs recording, and red-flag resolution routes."""

from datetime import date

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.api.deps import CurrentActor, get_client_ip, require_staff_roles
from app.db.base import utc_now
from app.db.session import get_db
from app.schemas.common import ApiResponse, MetaInfo
from app.schemas.triage import (
    RedFlagEventOut,
    RedFlagResolutionRequest,
    TriageEncounterDetailOut,
    TriageQueueItemOut,
    VitalRecordResultOut,
    VitalSignCreateRequest,
)
from app.services.triage import (
    get_triage_encounter_detail,
    list_triage_queue,
    record_encounter_vitals,
    resolve_red_flag_event,
)


router = APIRouter(prefix="/triage", tags=["Nurse Triage & Vitals"])


@router.get("/queue", response_model=ApiResponse[list[TriageQueueItemOut]])
def get_triage_queue(
    department_id: int | None = None,
    service_date: date | None = None,
    _actor: CurrentActor = Depends(require_staff_roles("triage_nurse", "doctor", "admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[list[TriageQueueItemOut]]:
    """List encounters for nurse triage review."""
    items = list_triage_queue(db, department_id=department_id, service_date=service_date)
    return ApiResponse[list[TriageQueueItemOut]](
        message="Triage queue retrieved",
        data=items,
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.get("/encounters/{encounter_id}", response_model=ApiResponse[TriageEncounterDetailOut])
def get_triage_detail(
    encounter_id: int,
    _actor: CurrentActor = Depends(require_staff_roles("triage_nurse", "doctor", "admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[TriageEncounterDetailOut]:
    """Retrieve intake answers, recorded vitals, and risk indicators for an encounter."""
    detail = get_triage_encounter_detail(db, encounter_id)
    return ApiResponse[TriageEncounterDetailOut](
        message="Triage workspace retrieved",
        data=detail,
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post(
    "/encounters/{encounter_id}/vitals",
    response_model=ApiResponse[VitalRecordResultOut],
    status_code=status.HTTP_201_CREATED,
)
def add_encounter_vitals(
    encounter_id: int,
    payload: VitalSignCreateRequest,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("triage_nurse", "doctor", "admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[VitalRecordResultOut]:
    """Record vital signs and evaluate deterministic demonstration threshold warnings."""
    result = record_encounter_vitals(
        db,
        encounter_id=encounter_id,
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return ApiResponse[VitalRecordResultOut](
        message="Vital signs recorded",
        data=result,
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post("/red-flags/{event_id}/resolve", response_model=ApiResponse[RedFlagEventOut])
def resolve_warning_event(
    event_id: int,
    payload: RedFlagResolutionRequest,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("triage_nurse", "doctor", "admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[RedFlagEventOut]:
    """Acknowledge, escalate, or override a deterministic warning indicator."""
    resolved = resolve_red_flag_event(
        db,
        event_id=event_id,
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return ApiResponse[RedFlagEventOut](
        message="Warning event updated",
        data=resolved,
        meta=MetaInfo(timestamp=utc_now()),
    )
