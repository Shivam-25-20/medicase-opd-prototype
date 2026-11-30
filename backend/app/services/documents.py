"""Secure private storage, magic-byte validation, and OCR provenance management."""

import hashlib
import io
from pathlib import Path
import re
import uuid

from fastapi import HTTPException, UploadFile, status
from pypdf import PdfReader
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import CurrentActor
from app.core.config import Settings
from app.db.base import utc_now
from app.models.document import DocumentExtraction, MedicalDocument
from app.models.patient import Encounter
from app.schemas.document import DocumentOcrUpdateRequest
from app.services.audit import record_audit_event
from app.services.intake import get_latest_consent, has_active_consent


DOCUMENT_STAFF_ROLES = {"triage_nurse", "doctor", "admin"}
PATIENT_UPLOAD_EDITABLE_STATUSES = {"registered", "kiosk_in_progress", "intake_completed"}

EXTENSION_TO_MIME = {
    ".pdf": "application/pdf",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
}

MIME_TO_CANONICAL_EXT = {
    "application/pdf": ".pdf",
    "image/jpeg": ".jpg",
    "image/png": ".png",
}


def detect_magic_mime(data: bytes) -> str | None:
    """Identify supported document MIME type strictly from file magic bytes."""
    if data.startswith(b"%PDF-"):
        return "application/pdf"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    return None


def sanitize_display_filename(raw_name: str | None) -> str:
    """Strip directory components and unsafe control characters from display filenames."""
    base = Path(raw_name or "document").name
    cleaned = re.sub(r"[\x00-\x1f\x7f<>:\"/\\|?*]+", "_", base).strip()
    return (cleaned or "document")[:200]


def authorize_document_encounter_access(
    db: Session,
    *,
    encounter_id: int,
    actor: CurrentActor,
    require_patient_consent: bool = False,
) -> Encounter:
    """Enforce role and encounter isolation for medical document operations."""
    encounter = db.get(Encounter, encounter_id)
    if encounter is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Encounter not found.")

    if actor.role == "patient":
        if actor.encounter_id != encounter.id or actor.patient_id != encounter.patient_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Patients may access only documents for their own active encounter.",
            )
        if require_patient_consent:
            consent = get_latest_consent(db, encounter.id)
            if not has_active_consent(consent):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Patient consent is required before uploading medical documents.",
                )
            if encounter.status not in PATIENT_UPLOAD_EDITABLE_STATUSES:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Documents can no longer be uploaded or modified after clinical review.",
                )
    elif actor.role not in DOCUMENT_STAFF_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions for clinical document access.",
        )

    return encounter


def resolve_safe_storage_path(settings: Settings, stored_filename: str) -> Path:
    """Resolve stored document path strictly inside private UPLOAD_DIR (blocks path traversal)."""
    base_dir = Path(settings.UPLOAD_DIR).resolve()
    base_dir.mkdir(parents=True, exist_ok=True)
    candidate = (base_dir / stored_filename).resolve()
    if not candidate.is_relative_to(base_dir) or candidate.parent != base_dir:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid storage path.")
    return candidate


async def store_uploaded_document(
    db: Session,
    *,
    encounter: Encounter,
    upload_file: UploadFile,
    document_category: str,
    actor: CurrentActor,
    ip_address: str,
    settings: Settings,
) -> MedicalDocument:
    """Validate file magic bytes, size, and PDF page limit, then store with a random filename."""
    display_name = sanitize_display_filename(upload_file.filename)
    ext = Path(display_name).suffix.lower()

    # Read up to max_upload_bytes + 1 so oversized payloads fail immediately without unbounded buffering.
    raw_bytes = await upload_file.read(settings.max_upload_bytes + 1)
    if len(raw_bytes) == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
    if len(raw_bytes) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"File exceeds maximum configured size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    detected_mime = detect_magic_mime(raw_bytes)
    if detected_mime is None:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Unsupported file content. Only valid PDF, JPEG, and PNG documents are allowed.",
        )

    if ext and EXTENSION_TO_MIME.get(ext) != detected_mime:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="File extension does not match verified document content.",
        )

    page_count: int | None = None
    if detected_mime == "application/pdf":
        try:
            reader = PdfReader(io.BytesIO(raw_bytes))
            page_count = len(reader.pages)
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded PDF is malformed or unreadable.",
            ) from exc
        if page_count < 1 or page_count > settings.MAX_PDF_PAGES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"PDF page count ({page_count}) exceeds allowed limit of {settings.MAX_PDF_PAGES} pages.",
            )

    canonical_ext = MIME_TO_CANONICAL_EXT[detected_mime]
    stored_filename = f"{uuid.uuid4().hex}{canonical_ext}"
    target_path = resolve_safe_storage_path(settings, stored_filename)
    target_path.write_bytes(raw_bytes)

    checksum = hashlib.sha256(raw_bytes).hexdigest()
    doc = MedicalDocument(
        encounter_id=encounter.id,
        patient_id=encounter.patient_id,
        document_category=document_category,
        original_filename=display_name,
        stored_filename=stored_filename,
        storage_path=stored_filename,
        mime_type=detected_mime,
        file_size_bytes=len(raw_bytes),
        page_count=page_count,
        sha256_checksum=checksum,
        extraction_status="pending",
        uploaded_by_user_id=actor.user.id if actor.user else None,
        uploaded_via="patient_kiosk" if actor.role == "patient" else "staff",
    )
    db.add(doc)
    db.flush()

    record_audit_event(
        db,
        event_type="document_uploaded",
        actor_user_id=actor.user.id if actor.user else None,
        actor_role=actor.role,
        target_type="medical_document",
        target_id=str(doc.id),
        encounter_id=encounter.id,
        ip_address=ip_address,
        details={
            "document_category": document_category,
            "mime_type": detected_mime,
            "file_size_bytes": len(raw_bytes),
            "page_count": page_count,
        },
    )
    db.commit()

    loaded = db.scalar(
        select(MedicalDocument)
        .options(joinedload(MedicalDocument.extraction))
        .where(MedicalDocument.id == doc.id)
    )
    assert loaded is not None
    return loaded


def get_authorized_document(
    db: Session,
    *,
    document_id: int,
    actor: CurrentActor,
    require_patient_editable: bool = False,
) -> MedicalDocument:
    """Fetch a document after verifying role and encounter-level authorization."""
    doc = db.scalar(
        select(MedicalDocument)
        .options(joinedload(MedicalDocument.extraction))
        .where(MedicalDocument.id == document_id)
    )
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    authorize_document_encounter_access(
        db,
        encounter_id=doc.encounter_id,
        actor=actor,
        require_patient_consent=require_patient_editable,
    )
    return doc


def save_document_ocr_result(
    db: Session,
    *,
    doc: MedicalDocument,
    payload: DocumentOcrUpdateRequest,
    actor: CurrentActor,
    ip_address: str,
) -> MedicalDocument:
    """Persist OCR extraction or manual correction while preserving raw OCR provenance."""
    now = utc_now()
    extraction = doc.extraction
    if extraction is None:
        extraction = DocumentExtraction(
            document_id=doc.id,
            raw_ocr_text=payload.raw_ocr_text,
            corrected_text=payload.corrected_text,
            ocr_engine=payload.ocr_engine,
            ocr_language=payload.ocr_language,
            average_confidence=payload.average_confidence,
            is_manually_corrected=payload.is_manually_corrected,
            corrected_by_user_id=actor.user.id if (payload.is_manually_corrected and actor.user) else None,
            corrected_at=now if payload.is_manually_corrected else None,
        )
        db.add(extraction)
    else:
        # Preserve original raw OCR text when recording manual corrections.
        if payload.raw_ocr_text is not None and not payload.is_manually_corrected:
            extraction.raw_ocr_text = payload.raw_ocr_text
        elif extraction.raw_ocr_text is None and payload.raw_ocr_text is not None:
            extraction.raw_ocr_text = payload.raw_ocr_text

        if payload.corrected_text is not None:
            extraction.corrected_text = payload.corrected_text
        if payload.average_confidence is not None:
            extraction.average_confidence = payload.average_confidence
        extraction.ocr_engine = payload.ocr_engine
        extraction.ocr_language = payload.ocr_language
        if payload.is_manually_corrected:
            extraction.is_manually_corrected = True
            extraction.corrected_by_user_id = actor.user.id if actor.user else None
            extraction.corrected_at = now

    doc.extraction_status = payload.extraction_status
    db.flush()

    record_audit_event(
        db,
        event_type="document_ocr_updated",
        actor_user_id=actor.user.id if actor.user else None,
        actor_role=actor.role,
        target_type="medical_document",
        target_id=str(doc.id),
        encounter_id=doc.encounter_id,
        ip_address=ip_address,
        details={
            "extraction_status": payload.extraction_status,
            "is_manually_corrected": payload.is_manually_corrected,
            "ocr_language": payload.ocr_language,
        },
    )
    db.commit()

    refreshed = db.scalar(
        select(MedicalDocument)
        .options(joinedload(MedicalDocument.extraction))
        .where(MedicalDocument.id == doc.id)
        .execution_options(populate_existing=True)
    )
    assert refreshed is not None
    return refreshed
