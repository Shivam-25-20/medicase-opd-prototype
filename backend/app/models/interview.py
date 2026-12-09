from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from backend.app.db.database import Base


class InterviewAnswer(Base):
    __tablename__ = "interview_answers"

    id = Column(Integer, primary_key=True, index=True)
    encounter_id = Column(Integer, ForeignKey("encounters.id", ondelete="CASCADE"), nullable=False, index=True)
    section = Column(String(50), nullable=False, index=True)
    question_id = Column(String(50), nullable=False, index=True)
    question_text_en = Column(Text, nullable=False)
    question_text_hi = Column(Text, nullable=False)
    answer_value = Column(Text, nullable=False)  # JSON or text string
    input_method = Column(String(30), default="touch_choice", nullable=False)  # touch_choice, text_typed, voice_transcript
    confidence_score = Column(Float, nullable=True)  # Voice recognition or OCR confidence if applicable
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    encounter = relationship("Encounter", back_populates="answers")

