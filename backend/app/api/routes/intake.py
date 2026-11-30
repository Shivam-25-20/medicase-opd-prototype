"""Patient kiosk and staff-assisted clinical intake routes."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import CurrentActor, get_client_ip, require_roles
from app.db.base import utc_now
from app.db.session import get_db
from app.schemas.common import ApiResponse, MetaInfo
from app.schemas.intake import (
    ConsentOut,
    ConsentRequest,
    EmergencyNoticePayload,
    InterviewAnswerOut,
    InterviewBatchSaveRequest,
    LanguageUpdateRequest,
    PatientEncounterStatusOut,
    PatientIntakeWorkspaceOut,
)
from app.services.intake import (
    build_intake_workspace,
    build_patient_status,
    load_encounter_with_access_check,
    record_or_update_consent,
    save_interview_answers,
    submit_patient_intake,
    withdraw_consent,
)


router = APIRouter(prefix="/intake/encounters", tags=["Patient Intake"])

ALLOWED_INTAKE_ROLES = ("patient", "receptionist", "triage_nurse", "doctor", "admin")


@router.get("/{encounter_id}", response_model=ApiResponse[PatientIntakeWorkspaceOut])
def get_intake_workspace(
    encounter_id: int,
    actor: CurrentActor = Depends(require_roles(*ALLOWED_INTAKE_ROLES)),
    db: Session = Depends(get_db),
) -> ApiResponse[PatientIntakeWorkspaceOut]:
    """Load bilingual department template, consent state, saved answers, and warnings."""
    encounter = load_encounter_with_access_check(db, encounter_id=encounter_id, actor=actor)
    workspace = build_intake_workspace(db, encounter, actor)
    return ApiResponse[PatientIntakeWorkspaceOut](
        message="Intake workspace retrieved",
        data=workspace,
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.patch("/{encounter_id}/language", response_model=ApiResponse[dict[str, str]])
def update_encounter_language(
    encounter_id: int,
    payload: LanguageUpdateRequest,
    actor: CurrentActor = Depends(require_roles(*ALLOWED_INTAKE_ROLES)),
    db: Session = Depends(get_db),
) -> ApiResponse[dict[str, str]]:
    """Persist patient's preferred language (en or hi) on the encounter."""
    encounter = load_encounter_with_access_check(db, encounter_id=encounter_id, actor=actor)
    encounter.selected_language = payload.selected_language
    db.commit()
    return ApiResponse[dict[str, str]](
        message="Language updated",
        data={"selected_language": encounter.selected_language},
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post("/{encounter_id}/consent", response_model=ApiResponse[ConsentOut])
def submit_consent(
    encounter_id: int,
    payload: ConsentRequest,
    request: Request,
    actor: CurrentActor = Depends(require_roles(*ALLOWED_INTAKE_ROLES)),
    db: Session = Depends(get_db),
) -> ApiResponse[ConsentOut]:
    """Record explicit patient consent acceptance or refusal."""
    encounter = load_encounter_with_access_check(db, encounter_id=encounter_id, actor=actor)
    consent = record_or_update_consent(
        db,
        encounter=encounter,
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return ApiResponse[ConsentOut](
        message="Consent recorded",
        data=ConsentOut.model_validate(consent),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post("/{encounter_id}/consent/withdraw", response_model=ApiResponse[ConsentOut])
def withdraw_encounter_consent(
    encounter_id: int,
    request: Request,
    actor: CurrentActor = Depends(require_roles(*ALLOWED_INTAKE_ROLES)),
    db: Session = Depends(get_db),
) -> ApiResponse[ConsentOut]:
    """Withdraw previously accepted intake consent for this encounter."""
    encounter = load_encounter_with_access_check(db, encounter_id=encounter_id, actor=actor)
    consent = withdraw_consent(
        db,
        encounter=encounter,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return ApiResponse[ConsentOut](
        message="Consent withdrawn",
        data=ConsentOut.model_validate(consent),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.put("/{encounter_id}/answers", response_model=ApiResponse[dict[str, object]])
def save_intake_answers(
    encounter_id: int,
    payload: InterviewBatchSaveRequest,
    actor: CurrentActor = Depends(require_roles(*ALLOWED_INTAKE_ROLES)),
    db: Session = Depends(get_db),
) -> ApiResponse[dict[str, object]]:
    """Save or revise guided clinical history and Review-of-Systems answers."""
    encounter = load_encounter_with_access_check(db, encounter_id=encounter_id, actor=actor)
    answers, emergency_notice = save_interview_answers(
        db,
        encounter=encounter,
        template_version_id=payload.template_version_id,
        answers_in=payload.answers,
        actor=actor,
    )
    return ApiResponse[dict[str, object]](
        message="Interview answers saved",
        data={
            "answers": [InterviewAnswerOut.model_validate(a) for a in answers],
            "emergency_notice": emergency_notice,
        },
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post("/{encounter_id}/submit", response_model=ApiResponse[dict[str, object]])
def finalize_patient_intake(
    encounter_id: int,
    request: Request,
    actor: CurrentActor = Depends(require_roles(*ALLOWED_INTAKE_ROLES)),
    db: Session = Depends(get_db),
) -> ApiResponse[dict[str, object]]:
    """Submit reviewed answers, finalize intake, and run deterministic emergency rules."""
    encounter = load_encounter_with_access_check(db, encounter_id=encounter_id, actor=actor)
    updated_enc, notice = submit_patient_intake(
        db,
        encounter=encounter,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return ApiResponse[dict[str, object]](
        message="Intake submitted",
        data={
            "encounter_id": updated_enc.id,
            "status": updated_enc.status,
            "intake_completed_at": updated_enc.intake_completed_at,
            "emergency_notice": notice,
        },
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.get("/{encounter_id}/status", response_model=ApiResponse[PatientEncounterStatusOut])
def get_patient_encounter_status(
    encounter_id: int,
    actor: CurrentActor = Depends(require_roles(*ALLOWED_INTAKE_ROLES)),
    db: Session = Depends(get_db),
) -> ApiResponse[PatientEncounterStatusOut]:
    """Return encounter status summary for the checked-in patient."""
    encounter = load_encounter_with_access_check(db, encounter_id=encounter_id, actor=actor)
    return ApiResponse[PatientEncounterStatusOut](
        message="Encounter status retrieved",
        data=build_patient_status(db, encounter),
        meta=MetaInfo(timestamp=utc_now()),
    )
