"""Configurable department intake templates and structured patient interview answers."""

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, utc_now


class IntakeTemplate(Base, TimestampMixin):
    """Department-specific guided interview template metadata."""

    __tablename__ = "intake_templates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    department_id: Mapped[int] = mapped_column(
        ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    name_hi: Mapped[str] = mapped_column(String(150), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    department: Mapped["Department"] = relationship(back_populates="intake_templates")
    versions: Mapped[list["IntakeTemplateVersion"]] = relationship(back_populates="template")


class IntakeTemplateVersion(Base):
    """Immutable versioned JSON schema for a department intake template."""

    __tablename__ = "intake_template_versions"
    __table_args__ = (
        UniqueConstraint("template_id", "version_number", name="uq_template_version"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    template_id: Mapped[int] = mapped_column(
        ForeignKey("intake_templates.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    schema_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    template: Mapped["IntakeTemplate"] = relationship(back_populates="versions")


class InterviewAnswer(Base, TimestampMixin):
    """Patient-reported structured response preserving original wording and explicit state."""

    __tablename__ = "interview_answers"
    __table_args__ = (
        UniqueConstraint("encounter_id", "question_key", name="uq_encounter_question_key"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    encounter_id: Mapped[int] = mapped_column(
        ForeignKey("encounters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    template_version_id: Mapped[int | None] = mapped_column(
        ForeignKey("intake_template_versions.id", ondelete="SET NULL"), nullable=True
    )
    section: Mapped[str] = mapped_column(String(64), nullable=False)
    question_key: Mapped[str] = mapped_column(String(128), nullable=False)
    question_label_snapshot: Mapped[str] = mapped_column(String(255), nullable=False)
    answer_state: Mapped[str] = mapped_column(String(32), default="not_asked", nullable=False)
    answer_value_json: Mapped[dict[str, Any] | list[Any] | str | None] = mapped_column(JSON, nullable=True)
    original_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    language: Mapped[str] = mapped_column(String(8), default="en", nullable=False)
    answered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
