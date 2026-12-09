import os
from typing import List, Optional, Tuple
from fastapi import UploadFile, HTTPException, status
from sqlalchemy.orm import Session
from backend.app.config import settings
from backend.app.models.document import MedicalDocument, DocumentExtraction
from backend.app.models.encounter import Encounter
from backend.app.models.patient import Patient
from backend.app.core.security import get_secure_storage_path
from backend.app.core.audit import log_audit_event

ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg"}
ALLOWED_MIME_TYPES = {"application/pdf", "image/png", "image/jpeg", "image/pjpeg"}


def save_uploaded_document(
    db: Session,
    encounter_id: int,
    file: UploadFile,
    doc_type: str = "other"
) -> MedicalDocument:
    # Verify encounter exists
    enc = db.query(Encounter).filter(Encounter.id == encounter_id).first()
    if not enc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Encounter ID {encounter_id} not found"
        )

    # Validate extension and MIME
    orig_name = file.filename or "unknown_file.pdf"
    _, ext = os.path.splitext(orig_name)
    ext = ext.lower()

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file extension '{ext}'. Supported: PDF, PNG, JPG/JPEG"
        )

    content_type = (file.content_type or "").lower()
    if content_type and content_type not in ALLOWED_MIME_TYPES and content_type != "application/octet-stream":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file MIME type '{content_type}'. Supported: PDF, PNG, JPG/JPEG",
        )

    # Read content incrementally so oversized payloads fail cleanly without buffering unbounded RAM
    max_bytes = settings.MAX_UPLOAD_SIZE_BYTES
    chunks: List[bytes] = []
    file_size = 0
    while True:
        chunk = file.file.read(64 * 1024)
        if not chunk:
            break
        file_size += len(chunk)
        if file_size > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File size exceeds maximum allowed {max_bytes} bytes",
            )
        chunks.append(chunk)
    content = b"".join(chunks)

    if file_size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty"
        )

    # Validate file header magic bytes match the claimed extension
    if ext == ".pdf" and not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file does not have a valid PDF signature (%PDF-).",
        )
    if ext == ".png" and not content.startswith(b"\x89PNG\r\n\x1a\n"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file does not have a valid PNG signature.",
        )
    if ext in (".jpg", ".jpeg") and not content.startswith(b"\xff\xd8\xff"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file does not have a valid JPEG signature.",
        )

    storage_filename, full_storage_path = get_secure_storage_path(orig_name)

    # Save to disk
    with open(full_storage_path, "wb") as f:
        f.write(content)

    doc = MedicalDocument(
        encounter_id=encounter_id,
        patient_id=enc.patient_id,
        original_filename=orig_name,
        storage_filename=storage_filename,
        file_type=file.content_type or "application/octet-stream",
        file_size_bytes=file_size,
        doc_type=doc_type,
        ocr_status="pending"
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    log_audit_event(
        db=db,
        event_type="document_uploaded",
        actor="patient",
        encounter_id=encounter_id,
        patient_id=enc.patient_id,
        description=f"Uploaded document {doc.id} ({doc_type})",
        metadata={"document_id": doc.id, "file_type": doc.file_type, "size_bytes": file_size}
    )

    return doc


def save_document_extraction(
    db: Session,
    document_id: int,
    raw_text: str,
    confidence: Optional[float] = None,
    edited_by: str = "patient"
) -> DocumentExtraction:
    doc = db.query(MedicalDocument).filter(MedicalDocument.id == document_id).first()
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document ID {document_id} not found"
        )

    # Check for existing extraction
    extraction = (
        db.query(DocumentExtraction)
        .filter(DocumentExtraction.document_id == document_id)
        .first()
    )

    if extraction:
        extraction.raw_extracted_text = raw_text
        extraction.edited_text = raw_text
        extraction.confidence = confidence
        extraction.edited_by = edited_by
    else:
        extraction = DocumentExtraction(
            document_id=document_id,
            raw_extracted_text=raw_text,
            edited_text=raw_text,
            confidence=confidence,
            is_manually_edited=False,
            edited_by=edited_by
        )
        db.add(extraction)

    doc.ocr_status = "completed" if (confidence is None or confidence > 0) else "manual_needed"
    db.commit()
    db.refresh(extraction)

    log_audit_event(
        db=db,
        event_type="ocr_completed",
        actor=edited_by,
        encounter_id=doc.encounter_id,
        patient_id=doc.patient_id,
        description=f"OCR extraction saved for document {document_id}",
        metadata={"document_id": document_id, "confidence": confidence}
    )

    return extraction


def update_extraction_text(
    db: Session,
    extraction_id: int,
    edited_text: str,
    edited_by: str = "clinician"
) -> DocumentExtraction:
    ext = db.query(DocumentExtraction).filter(DocumentExtraction.id == extraction_id).first()
    if not ext:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Extraction ID {extraction_id} not found"
        )

    ext.edited_text = edited_text
    ext.is_manually_edited = True
    ext.edited_by = edited_by
    db.commit()
    db.refresh(ext)

    log_audit_event(
        db=db,
        event_type="ocr_text_edited",
        actor=edited_by,
        encounter_id=ext.document.encounter_id if ext.document else None,
        patient_id=ext.document.patient_id if ext.document else None,
        description=f"Extracted OCR text edited for extraction ID {extraction_id}",
        metadata={"extraction_id": extraction_id, "edited_by": edited_by}
    )
    return ext


def list_encounter_documents(db: Session, encounter_id: int) -> List[MedicalDocument]:
    return (
        db.query(MedicalDocument)
        .filter(MedicalDocument.encounter_id == encounter_id)
        .order_by(MedicalDocument.id.asc())
        .all()
    )


def get_document(db: Session, document_id: int) -> MedicalDocument:
    doc = db.query(MedicalDocument).filter(MedicalDocument.id == document_id).first()
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document ID {document_id} not found"
        )
    return doc

