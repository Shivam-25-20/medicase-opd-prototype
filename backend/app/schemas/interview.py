from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class InterviewAnswerCreate(BaseModel):
    section: str = Field(..., description="Section key (e.g., chief_complaint, associated_symptoms, past_medical, review_of_systems)")
    question_id: str = Field(..., description="Unique question identifier (e.g., cc_main, cc_duration)")
    question_text_en: str = Field(..., description="English question label")
    question_text_hi: str = Field(..., description="Hindi question label")
    answer_value: str = Field(..., description="Answer text or JSON-encoded selection")
    input_method: str = Field(default="touch_choice", description="touch_choice, text_typed, voice_transcript")
    confidence_score: Optional[float] = Field(default=None, description="Voice transcript confidence (0.0 to 1.0)")


class InterviewBatchSubmit(BaseModel):
    encounter_id: int
    answers: List[InterviewAnswerCreate]
    cleared_question_ids: List[str] = Field(
        default_factory=list,
        description="Optional list of question IDs cleared by the patient during edit/resubmission",
    )


class InterviewAnswerResponse(BaseModel):
    id: int
    encounter_id: int
    section: str
    question_id: str
    question_text_en: str
    question_text_hi: str
    answer_value: str
    input_method: str
    confidence_score: Optional[float]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class RedFlagAlert(BaseModel):
    rule_id: str
    severity: str = "EMERGENCY"  # EMERGENCY, URGENT
    symptom: str
    title_en: str
    title_hi: str
    message_en: str
    message_hi: str
    action_en: str
    action_hi: str
    source_question_id: str
    matched_value: str


class RedFlagEvaluationResult(BaseModel):
    has_red_flags: bool
    alerts: List[RedFlagAlert] = []

