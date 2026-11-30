"""Doctor consultation queue, AI/demo draft review, clinical notes, prescriptions, and follow-up APIs."""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import CurrentActor, get_client_ip, require_staff_roles
from app.core.config import Settings, get_settings
from app.db.base import utc_now
from app.db.session import get_db
from app.schemas.common import ApiResponse, MetaInfo
from app.schemas.doctor import (
    AllergyCheckRequest,
    AllergyCheckResultOut,
    ClinicalNoteAmendRequest,
    ClinicalNoteOut,
    ClinicalNoteUpsertRequest,
    DoctorEncounterDetailOut,
    DoctorQueueItemOut,
    DraftEditRequest,
    EncounterAIDraftOut,
    EncounterTransferRequest,
    FollowUpComparisonOut,
    GenerateDraftRequest,
    PrescriptionCreateRequest,
    PrescriptionOut,
    PrescriptionSignRequest,
)
from app.schemas.reception import EncounterOut
from app.services.ai_summary import generate_and_persist_summary_draft
from app.services.audit import record_audit_event
from app.services.doctor import (
    _load_encounter_full,
    amend_clinical_note,
    build_doctor_encounter_detail,
    build_follow_up_comparison,
    create_draft_prescription,
    edit_ai_draft,
    list_doctor_queue,
    perform_queue_action,
    run_allergy_cross_check,
    sign_clinical_note,
    sign_prescription,
    transfer_encounter_department,
    upsert_clinical_note,
)
from app.services.pdf_export import generate_encounter_summary_pdf
from app.services.reception import serialize_encounter


router = APIRouter(prefix="/doctor", tags=["Doctor Consultation & Documentation"])


@router.get("/queue", response_model=ApiResponse[list[DoctorQueueItemOut]])
def get_doctor_queue(
    department_id: int | None = None,
    service_date: date | None = None,
    include_completed: bool = False,
    _actor: CurrentActor = Depends(require_staff_roles("doctor", "admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[list[DoctorQueueItemOut]]:
    """Return doctor consultation queue ordered by staff escalation, FIFO created_at, and token."""
    items = list_doctor_queue(
        db,
        department_id=department_id,
        service_date=service_date,
        include_completed=include_completed,
    )
    return ApiResponse[list[DoctorQueueItemOut]](
        message="Doctor queue retrieved",
        data=items,
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post("/queue/call-next", response_model=ApiResponse[EncounterOut])
def call_next_patient(
    request: Request,
    department_id: int | None = None,
    actor: CurrentActor = Depends(require_staff_roles("doctor")),
    db: Session = Depends(get_db),
) -> ApiResponse[EncounterOut]:
    """Call the next highest-priority waiting patient in the doctor's department."""
    enc = perform_queue_action(
        db,
        encounter_id=None,
        action="call_next",
        actor=actor,
        ip_address=get_client_ip(request),
        department_id=department_id,
    )
    return ApiResponse[EncounterOut](
        message="Next patient called",
        data=serialize_encounter(_load_encounter_full(db, enc.id)),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post("/encounters/{encounter_id}/call", response_model=ApiResponse[EncounterOut])
def call_specific_patient(
    encounter_id: int,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("doctor")),
    db: Session = Depends(get_db),
) -> ApiResponse[EncounterOut]:
    """Call a specific waiting patient into consultation."""
    enc = perform_queue_action(
        db,
        encounter_id=encounter_id,
        action="call",
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return ApiResponse[EncounterOut](
        message="Patient token called",
        data=serialize_encounter(_load_encounter_full(db, enc.id)),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post("/encounters/{encounter_id}/recall", response_model=ApiResponse[EncounterOut])
def recall_patient_token(
    encounter_id: int,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("doctor")),
    db: Session = Depends(get_db),
) -> ApiResponse[EncounterOut]:
    """Recall a currently called patient token."""
    enc = perform_queue_action(
        db,
        encounter_id=encounter_id,
        action="recall",
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return ApiResponse[EncounterOut](
        message="Patient token recalled",
        data=serialize_encounter(_load_encounter_full(db, enc.id)),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post("/encounters/{encounter_id}/no-show", response_model=ApiResponse[EncounterOut])
def mark_encounter_no_show(
    encounter_id: int,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("doctor")),
    db: Session = Depends(get_db),
) -> ApiResponse[EncounterOut]:
    """Mark an encounter as no-show with encounter status history."""
    enc = perform_queue_action(
        db,
        encounter_id=encounter_id,
        action="no_show",
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return ApiResponse[EncounterOut](
        message="Encounter marked as no-show",
        data=serialize_encounter(_load_encounter_full(db, enc.id)),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post("/encounters/{encounter_id}/transfer", response_model=ApiResponse[EncounterOut])
def transfer_encounter(
    encounter_id: int,
    payload: EncounterTransferRequest,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("doctor", "admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[EncounterOut]:
    """Transfer an encounter to another OPD department preserving encounter history."""
    enc = transfer_encounter_department(
        db,
        encounter_id=encounter_id,
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return ApiResponse[EncounterOut](
        message="Encounter transferred to department",
        data=serialize_encounter(_load_encounter_full(db, enc.id)),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.get("/encounters/{encounter_id}", response_model=ApiResponse[DoctorEncounterDetailOut])
def get_doctor_encounter_detail(
    encounter_id: int,
    _actor: CurrentActor = Depends(require_staff_roles("doctor", "admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[DoctorEncounterDetailOut]:
    """Return full clinical consultation view for doctor review."""
    detail = build_doctor_encounter_detail(db, encounter_id)
    return ApiResponse[DoctorEncounterDetailOut](
        message="Doctor encounter workspace retrieved",
        data=detail,
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.get("/encounters/{encounter_id}/follow-up-comparison", response_model=ApiResponse[FollowUpComparisonOut])
def get_follow_up_comparison(
    encounter_id: int,
    _actor: CurrentActor = Depends(require_staff_roles("doctor", "admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[FollowUpComparisonOut]:
    """Return objective vital-sign comparison against the most recent prior visit."""
    enc = _load_encounter_full(db, encounter_id)
    return ApiResponse[FollowUpComparisonOut](
        message="Follow-up comparison retrieved",
        data=build_follow_up_comparison(db, enc),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post(
    "/encounters/{encounter_id}/ai-draft",
    response_model=ApiResponse[EncounterAIDraftOut],
    status_code=status.HTTP_201_CREATED,
)
def generate_summary_draft(
    encounter_id: int,
    request: Request,
    payload: GenerateDraftRequest = GenerateDraftRequest(),
    actor: CurrentActor = Depends(require_staff_roles("doctor")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[EncounterAIDraftOut]:
    """Generate a Gemini AI draft or deterministic demo summary (never diagnoses or prescribes)."""
    enc = _load_encounter_full(db, encounter_id)
    draft = generate_and_persist_summary_draft(
        db,
        encounter=enc,
        force_deterministic_demo=payload.force_deterministic_demo,
        actor_user_id=actor.user.id if actor.user else None,
        actor_role=actor.role,
        ip_address=get_client_ip(request),
        settings=settings,
    )
    return ApiResponse[EncounterAIDraftOut](
        message="Clinical history draft generated",
        data=EncounterAIDraftOut.model_validate(draft),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.patch("/ai-drafts/{draft_id}", response_model=ApiResponse[EncounterAIDraftOut])
def update_summary_draft(
    draft_id: int,
    payload: DraftEditRequest,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("doctor")),
    db: Session = Depends(get_db),
) -> ApiResponse[EncounterAIDraftOut]:
    """Edit an AI/demo draft without overwriting original source intake or OCR records."""
    updated = edit_ai_draft(
        db,
        draft_id=draft_id,
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return ApiResponse[EncounterAIDraftOut](
        message="Summary draft updated",
        data=updated,
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post(
    "/encounters/{encounter_id}/notes",
    response_model=ApiResponse[ClinicalNoteOut],
    status_code=status.HTTP_201_CREATED,
)
def create_clinical_note(
    encounter_id: int,
    payload: ClinicalNoteUpsertRequest,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("doctor")),
    db: Session = Depends(get_db),
) -> ApiResponse[ClinicalNoteOut]:
    """Create a new doctor clinical documentation draft."""
    note = upsert_clinical_note(
        db,
        encounter_id=encounter_id,
        note_id=None,
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return ApiResponse[ClinicalNoteOut](
        message="Clinical note saved",
        data=ClinicalNoteOut.model_validate(note),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.put("/encounters/{encounter_id}/notes/{note_id}", response_model=ApiResponse[ClinicalNoteOut])
def update_clinical_note(
    encounter_id: int,
    note_id: int,
    payload: ClinicalNoteUpsertRequest,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("doctor")),
    db: Session = Depends(get_db),
) -> ApiResponse[ClinicalNoteOut]:
    """Update an unsigned clinical note (signed notes are immutable)."""
    note = upsert_clinical_note(
        db,
        encounter_id=encounter_id,
        note_id=note_id,
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return ApiResponse[ClinicalNoteOut](
        message="Clinical note updated",
        data=ClinicalNoteOut.model_validate(note),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post("/encounters/{encounter_id}/notes/{note_id}/sign", response_model=ApiResponse[ClinicalNoteOut])
def sign_clinical_note_endpoint(
    encounter_id: int,
    note_id: int,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("doctor")),
    db: Session = Depends(get_db),
) -> ApiResponse[ClinicalNoteOut]:
    """Sign and finalize a doctor clinical note."""
    note = sign_clinical_note(
        db,
        encounter_id=encounter_id,
        note_id=note_id,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return ApiResponse[ClinicalNoteOut](
        message="Clinical note signed",
        data=ClinicalNoteOut.model_validate(note),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post(
    "/encounters/{encounter_id}/notes/{note_id}/amend",
    response_model=ApiResponse[ClinicalNoteOut],
    status_code=status.HTTP_201_CREATED,
)
def amend_clinical_note_endpoint(
    encounter_id: int,
    note_id: int,
    payload: ClinicalNoteAmendRequest,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("doctor")),
    db: Session = Depends(get_db),
) -> ApiResponse[ClinicalNoteOut]:
    """Create a traceable amendment linked to a previously signed clinical note."""
    note = amend_clinical_note(
        db,
        encounter_id=encounter_id,
        note_id=note_id,
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return ApiResponse[ClinicalNoteOut](
        message="Clinical note amendment recorded",
        data=ClinicalNoteOut.model_validate(note),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post("/encounters/{encounter_id}/prescriptions/allergy-check", response_model=ApiResponse[AllergyCheckResultOut])
def check_prescription_allergies(
    encounter_id: int,
    payload: AllergyCheckRequest,
    _actor: CurrentActor = Depends(require_staff_roles("doctor")),
    db: Session = Depends(get_db),
) -> ApiResponse[AllergyCheckResultOut]:
    """Run deterministic structured allergy cross-check before signing a prescription."""
    enc = _load_encounter_full(db, encounter_id)
    result = run_allergy_cross_check(db, patient_id=enc.patient_id, medications=payload.medications)
    return ApiResponse[AllergyCheckResultOut](
        message="Allergy cross-check completed",
        data=result,
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post(
    "/encounters/{encounter_id}/prescriptions",
    response_model=ApiResponse[PrescriptionOut],
    status_code=status.HTTP_201_CREATED,
)
def create_prescription_draft(
    encounter_id: int,
    payload: PrescriptionCreateRequest,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("doctor")),
    db: Session = Depends(get_db),
) -> ApiResponse[PrescriptionOut]:
    """Create a draft outpatient prescription with deterministic allergy cross-check metadata."""
    rx = create_draft_prescription(
        db,
        encounter_id=encounter_id,
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return ApiResponse[PrescriptionOut](
        message="Prescription draft created",
        data=PrescriptionOut.model_validate(rx),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post("/prescriptions/{prescription_id}/sign", response_model=ApiResponse[PrescriptionOut])
def sign_prescription_endpoint(
    prescription_id: int,
    payload: PrescriptionSignRequest,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("doctor")),
    db: Session = Depends(get_db),
) -> ApiResponse[PrescriptionOut]:
    """Sign a prescription after checking allergy conflicts or manual unmapped acknowledgements."""
    rx = sign_prescription(
        db,
        prescription_id=prescription_id,
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return ApiResponse[PrescriptionOut](
        message="Prescription signed",
        data=PrescriptionOut.model_validate(rx),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.get("/encounters/{encounter_id}/export-pdf")
def export_encounter_pdf(
    encounter_id: int,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("doctor", "admin")),
    db: Session = Depends(get_db),
) -> Response:
    """Export bilingual (English + Devanagari Hindi) encounter summary PDF."""
    detail = build_doctor_encounter_detail(db, encounter_id)
    pdf_bytes = generate_encounter_summary_pdf(db, detail)
    record_audit_event(
        db,
        event_type="encounter_pdf_exported",
        actor_user_id=actor.user.id if actor.user else None,
        actor_role=actor.role,
        target_type="encounter",
        target_id=str(encounter_id),
        encounter_id=encounter_id,
        ip_address=get_client_ip(request),
    )
    db.commit()

    filename = f"medicase_{detail.encounter_code}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )
