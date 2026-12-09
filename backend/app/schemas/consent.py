from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class ConsentCreate(BaseModel):
    patient_id: int
    encounter_id: Optional[int] = None
    consent_type: str = Field(
        default="intake_and_history",
        description="Type of consent: intake_and_history, document_ocr, ai_summary_generation"
    )
    language: str = Field(default="en", description="Consent language: 'en' or 'hi'")
    consent_text: str = Field(..., min_length=10, description="Full consent statement agreed to by patient")


class ConsentWithdraw(BaseModel):
    withdrawal_reason: Optional[str] = Field(default=None, max_length=255)


class ConsentResponse(BaseModel):
    id: int
    patient_id: int
    encounter_id: Optional[int]
    consent_type: str
    status: str  # granted, withdrawn
    language: str
    consent_text: str
    withdrawn_at: Optional[datetime]
    withdrawal_reason: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# Standard default consent texts in English and Hindi for kiosk intake
CONSENT_TEMPLATES = {
    "en": {
        "intake_and_history": (
            "I explicitly consent to providing my medical symptoms, history, and medication details "
            "for the purpose of generating a preliminary clinical summary draft for healthcare provider review. "
            "I understand this is an educational prototype and does not provide medical diagnosis or treatment."
        ),
        "document_ocr": (
            "I consent to uploading synthetic or sample medical documents to be processed by client-side OCR "
            "for text extraction and clinical review."
        ),
        "ai_summary_generation": (
            "I consent to having my reported information organized into a structured clinical summary draft "
            "by an AI assistant or deterministic rule engine for review by an attending medical professional."
        )
    },
    "hi": {
        "intake_and_history": (
            "मैं डॉक्टर की समीक्षा के लिए प्रारंभिक नैदानिक सारांश तैयार करने के उद्देश्य से अपने लक्षणों, "
            "चिकित्सा इतिहास और दवा विवरण प्रदान करने की स्पष्ट सहमति देता/देती हूँ। "
            "मैं समझता/समझती हूँ कि यह एक शैक्षणिक प्रोटोटाइप है और चिकित्सीय निदान या उपचार प्रदान नहीं करता है।"
        ),
        "document_ocr": (
            "मैं पाठ निष्कर्षण और नैदानिक समीक्षा के लिए ओसीआर (OCR) द्वारा संसाधित किए जाने वाले "
            "दस्तावेजों को अपलोड करने की सहमति देता/देती हूँ।"
        ),
        "ai_summary_generation": (
            "मैं एक उपस्थित चिकित्सा पेशेवर द्वारा समीक्षा के लिए एआई सहायक या नियतात्मक इंजन द्वारा "
            "अपनी रिपोर्ट की गई जानकारी को एक संरचित नैदानिक सारांश में व्यवस्थित करने की सहमति देता/देती हूँ।"
        )
    }
}

