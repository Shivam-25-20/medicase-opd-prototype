from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class DocumentExtractionBase(BaseModel):
    raw_extracted_text: str
    edited_text: str
    confidence: Optional[float] = Field(default=None, description="OCR confidence score 0.0 - 100.0")
    is_manually_edited: bool = False
    edited_by: Optional[str] = None
    extracted_entities: Optional[Dict[str, Any]] = None


class DocumentExtractionCreate(DocumentExtractionBase):
    pass


class DocumentExtractionUpdate(BaseModel):
    edited_text: str = Field(..., min_length=1, description="Clinician or patient-corrected extracted text")
    edited_by: str = Field(default="clinician", description="Who performed the edit: patient or clinician")


class DocumentExtractionResponse(DocumentExtractionBase):
    id: int
    document_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class DocumentResponse(BaseModel):
    id: int
    encounter_id: int
    patient_id: int
    original_filename: str
    file_type: str
    file_size_bytes: int
    doc_type: str
    ocr_status: str
    upload_timestamp: datetime
    extractions: List[DocumentExtractionResponse] = []

    class Config:
        from_attributes = True

