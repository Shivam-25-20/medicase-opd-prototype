from typing import List, Optional
from fastapi import APIRouter, Depends, UploadFile, File, Form, status, Query
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from backend.app.api.deps import bearer_scheme, enforce_encounter_scope_if_present
from backend.app.db.database import get_db
from backend.app.models.document import DocumentExtraction, MedicalDocument
from backend.app.schemas.common import APIResponse
from backend.app.schemas.document import (
    DocumentResponse,
    DocumentExtractionResponse,
    DocumentExtractionUpdate,
)
from backend.app.services.document_service import (
    save_uploaded_document,
    save_document_extraction,
    update_extraction_text,
    list_encounter_documents,
)

router = APIRouter()


@router.post("/upload", response_model=APIResponse[DocumentResponse], status_code=status.HTTP_201_CREATED)
def upload_medical_document(
    encounter_id: int = Form(...),
    doc_type: str = Form(default="other"),
    file: UploadFile = File(...),
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db)
):
    enforce_encounter_scope_if_present(db, encounter_id, credentials)
    doc = save_uploaded_document(
        db=db,
        encounter_id=encounter_id,
        file=file,
        doc_type=doc_type
    )
    return APIResponse(
        success=True,
        message=f"Document '{doc.original_filename}' uploaded successfully",
        data=DocumentResponse.model_validate(doc)
    )


@router.post("/{document_id}/extractions", response_model=APIResponse[DocumentExtractionResponse])
def save_extraction(
    document_id: int,
    raw_text: str = Form(...),
    confidence: Optional[float] = Form(default=None),
    edited_by: str = Form(default="patient"),
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db)
):
    doc = db.query(MedicalDocument).filter(MedicalDocument.id == document_id).first()
    enforce_encounter_scope_if_present(db, doc.encounter_id if doc else -1, credentials)
    extraction = save_document_extraction(
        db=db,
        document_id=document_id,
        raw_text=raw_text,
        confidence=confidence,
        edited_by=edited_by
    )
    return APIResponse(
        success=True,
        message="OCR extraction saved",
        data=DocumentExtractionResponse.model_validate(extraction)
    )


@router.put("/extractions/{extraction_id}", response_model=APIResponse[DocumentExtractionResponse])
def update_extraction(
    extraction_id: int,
    update_in: DocumentExtractionUpdate,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db)
):
    ext_row = db.query(DocumentExtraction).filter(DocumentExtraction.id == extraction_id).first()
    target_enc_id = ext_row.document.encounter_id if ext_row and ext_row.document else -1
    enforce_encounter_scope_if_present(db, target_enc_id, credentials)
    ext = update_extraction_text(
        db=db,
        extraction_id=extraction_id,
        edited_text=update_in.edited_text,
        edited_by=update_in.edited_by
    )
    return APIResponse(
        success=True,
        message="Extraction text updated and flagged as manually edited",
        data=DocumentExtractionResponse.model_validate(ext)
    )


@router.get("/encounters/{encounter_id}", response_model=APIResponse[List[DocumentResponse]])
def get_documents_by_encounter(
    encounter_id: int,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    enforce_encounter_scope_if_present(db, encounter_id, credentials)
    docs = list_encounter_documents(db, encounter_id)
    return APIResponse(
        success=True,
        message="Encounter documents retrieved",
        data=[DocumentResponse.model_validate(d) for d in docs]
    )

