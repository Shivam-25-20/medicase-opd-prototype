"""Medical document upload, private preview/download, chronological listing, and OCR routes."""

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import CurrentActor, get_client_ip, require_roles, require_staff_roles
from app.core.config import Settings, get_settings
from app.db.base import utc_now
from app.db.session import get_db
from app.models.document import MedicalDocument
from app.models.patient import Patient
from app.schemas.common import ApiResponse, MetaInfo
from app.schemas.document import (
    DocumentCategory,
    DocumentLimitsOut,
    DocumentOcrUpdateRequest,
    MedicalDocumentOut,
)
from app.services.audit import record_audit_event
from app.services.documents import (
    authorize_document_encounter_access,
    get_authorized_document,
    resolve_safe_storage_path,
    sanitize_display_filename,
    save_document_ocr_result,
    store_uploaded_document,
)


router = APIRouter(tags=["Medical Documents & OCR"])

ALLOWED_DOC_ROLES = ("patient", "triage_nurse", "doctor", "admin")


@router.get("/documents/limits", response_model=ApiResponse[DocumentLimitsOut])
def get_document_limits(
    _actor: CurrentActor = Depends(require_roles(*ALLOWED_DOC_ROLES)),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[DocumentLimitsOut]:
    """Return configured upload size, PDF page limit, and accepted MIME types."""
    return ApiResponse[DocumentLimitsOut](
        message="Document upload limits",
        data=DocumentLimitsOut(
            max_upload_size_mb=settings.MAX_UPLOAD_SIZE_MB,
            max_upload_bytes=settings.max_upload_bytes,
            max_pdf_pages=settings.MAX_PDF_PAGES,
            allowed_mime_types=["application/pdf", "image/jpeg", "image/png"],
        ),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post(
    "/encounters/{encounter_id}/documents",
    response_model=ApiResponse[MedicalDocumentOut],
    status_code=status.HTTP_201_CREATED,
)
async def upload_encounter_document(
    encounter_id: int,
    request: Request,
    file: UploadFile = File(...),
    document_category: DocumentCategory = Form(default="other"),
    actor: CurrentActor = Depends(require_roles(*ALLOWED_DOC_ROLES)),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[MedicalDocumentOut]:
    """Validate and store an uploaded medical document in private storage."""
    encounter = authorize_document_encounter_access(
        db,
        encounter_id=encounter_id,
        actor=actor,
        require_patient_consent=True,
    )
    doc = await store_uploaded_document(
        db,
        encounter=encounter,
        upload_file=file,
        document_category=document_category,
        actor=actor,
        ip_address=get_client_ip(request),
        settings=settings,
    )
    return ApiResponse[MedicalDocumentOut](
        message="Medical document uploaded",
        data=MedicalDocumentOut.model_validate(doc),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.get("/encounters/{encounter_id}/documents", response_model=ApiResponse[list[MedicalDocumentOut]])
def list_encounter_documents(
    encounter_id: int,
    actor: CurrentActor = Depends(require_roles(*ALLOWED_DOC_ROLES)),
    db: Session = Depends(get_db),
) -> ApiResponse[list[MedicalDocumentOut]]:
    """List documents associated with an encounter in chronological order."""
    authorize_document_encounter_access(db, encounter_id=encounter_id, actor=actor)
    docs = db.scalars(
        select(MedicalDocument)
        .options(joinedload(MedicalDocument.extraction))
        .where(MedicalDocument.encounter_id == encounter_id)
        .order_by(MedicalDocument.created_at.asc(), MedicalDocument.id.asc())
    ).all()
    return ApiResponse[list[MedicalDocumentOut]](
        message="Encounter documents retrieved",
        data=[MedicalDocumentOut.model_validate(d) for d in docs],
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.get("/patients/{patient_id}/documents", response_model=ApiResponse[list[MedicalDocumentOut]])
def list_patient_document_history(
    patient_id: int,
    _actor: CurrentActor = Depends(require_staff_roles("triage_nurse", "doctor", "admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[list[MedicalDocumentOut]]:
    """Chronological medical document history across encounters for authorized clinical staff."""
    if db.get(Patient, patient_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found.")

    docs = db.scalars(
        select(MedicalDocument)
        .options(joinedload(MedicalDocument.extraction))
        .where(MedicalDocument.patient_id == patient_id)
        .order_by(MedicalDocument.created_at.asc(), MedicalDocument.id.asc())
    ).all()
    return ApiResponse[list[MedicalDocumentOut]](
        message="Chronological patient documents retrieved",
        data=[MedicalDocumentOut.model_validate(d) for d in docs],
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.get("/documents/{document_id}/content")
def download_or_preview_document(
    document_id: int,
    request: Request,
    actor: CurrentActor = Depends(require_roles(*ALLOWED_DOC_ROLES)),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> FileResponse:
    """Serve a stored medical document through authenticated access with hardened headers."""
    doc = get_authorized_document(db, document_id=document_id, actor=actor)
    file_path = resolve_safe_storage_path(settings, doc.stored_filename)
    if not file_path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored document file missing.")

    record_audit_event(
        db,
        event_type="document_accessed",
        actor_user_id=actor.user.id if actor.user else None,
        actor_role=actor.role,
        target_type="medical_document",
        target_id=str(doc.id),
        encounter_id=doc.encounter_id,
        ip_address=get_client_ip(request),
    )
    db.commit()

    safe_name = sanitize_display_filename(doc.original_filename)
    return FileResponse(
        path=file_path,
        media_type=doc.mime_type,
        filename=safe_name,
        headers={
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
            "Content-Security-Policy": "default-src 'none'; sandbox",
            "Content-Disposition": f'inline; filename="{safe_name}"',
        },
    )


@router.put("/documents/{document_id}/ocr", response_model=ApiResponse[MedicalDocumentOut])
def update_document_ocr_text(
    document_id: int,
    payload: DocumentOcrUpdateRequest,
    request: Request,
    actor: CurrentActor = Depends(require_roles(*ALLOWED_DOC_ROLES)),
    db: Session = Depends(get_db),
) -> ApiResponse[MedicalDocumentOut]:
    """Save OCR-extracted text or manual text corrections while preserving raw OCR text."""
    doc = get_authorized_document(
        db,
        document_id=document_id,
        actor=actor,
        require_patient_editable=(actor.role == "patient"),
    )
    updated = save_document_ocr_result(
        db,
        doc=doc,
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return ApiResponse[MedicalDocumentOut](
        message="Document extraction saved",
        data=MedicalDocumentOut.model_validate(updated),
        meta=MetaInfo(timestamp=utc_now()),
    )
