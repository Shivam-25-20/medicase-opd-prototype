import json
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from backend.app.models.encounter import Encounter
from backend.app.models.patient import Patient
from backend.app.models.interview import InterviewAnswer
from backend.app.models.document import MedicalDocument, DocumentExtraction
from backend.app.models.summary import ClinicalSummary, SummaryRevision
from backend.app.schemas.summary import (
    ClinicalSummarySchema,
    SummaryReviewRequest,
    ClinicalSummaryResponse,
)
from backend.app.services.consent_service import get_active_consent
from backend.app.services.demo_summary_generator import build_deterministic_demo_summary
from backend.app.services.gemini_client import generate_gemini_summary
from backend.app.core.audit import log_audit_event


def generate_or_get_summary(
    db: Session,
    encounter_id: int,
    force_regenerate: bool = False
) -> ClinicalSummary:
    encounter = db.query(Encounter).filter(Encounter.id == encounter_id).first()
    if not encounter:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Encounter ID {encounter_id} not found"
        )

    # Check for existing summary
    existing_summary = (
        db.query(ClinicalSummary)
        .filter(ClinicalSummary.encounter_id == encounter_id)
        .first()
    )

    if existing_summary and not force_regenerate:
        return existing_summary

    # Ensure patient has granted intake consent
    consent = get_active_consent(db, encounter.patient_id, consent_type="intake_and_history")
    if not consent:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot generate clinical summary without explicit active patient consent."
        )

    patient = encounter.patient
    # Gather answers
    answers = (
        db.query(InterviewAnswer)
        .filter(InterviewAnswer.encounter_id == encounter_id)
        .all()
    )
    answers_data = [
        {
            "question_id": a.question_id,
            "section": a.section,
            "answer_value": a.answer_value
        }
        for a in answers
    ]

    # Gather document extractions
    documents = (
        db.query(MedicalDocument)
        .filter(MedicalDocument.encounter_id == encounter_id)
        .all()
    )
    docs_data = []
    for d in documents:
        for ext in d.extractions:
            docs_data.append({
                "filename": d.original_filename,
                "doc_type": d.doc_type,
                "raw_text": ext.raw_extracted_text,
                "edited_text": ext.edited_text
            })

    # Gather red flags
    red_flags_list = []
    if encounter.red_flag_details:
        try:
            red_flags_list = json.loads(encounter.red_flag_details)
        except Exception:
            red_flags_list = []

    # Attempt AI generation via Gemini
    summary_schema: Optional[ClinicalSummarySchema] = generate_gemini_summary(
        patient_ref=patient.patient_ref,
        encounter_ref=encounter.encounter_ref,
        patient_age=patient.age,
        patient_gender=patient.gender,
        answers=answers_data,
        documents_extractions=docs_data,
        red_flags=red_flags_list,
    )

    # Safe deterministic fallback if AI was unavailable or failed
    if not summary_schema:
        summary_schema = build_deterministic_demo_summary(
            patient_ref=patient.patient_ref,
            encounter_ref=encounter.encounter_ref,
            patient_age=patient.age,
            patient_gender=patient.gender,
            answers=answers_data,
            documents_extractions=docs_data,
            red_flags=red_flags_list,
        )

    json_str = summary_schema.model_dump_json()

    prev_status = existing_summary.status if existing_summary else "none"
    if existing_summary:
        existing_summary.structured_data = json_str
        existing_summary.generation_source = summary_schema.generation_source
        existing_summary.status = "draft"
        existing_summary.reviewed_by = None
        existing_summary.reviewed_at = None
        existing_summary.clinician_notes = None
        existing_summary.updated_at = datetime.now(timezone.utc)
        db_summary = existing_summary
    else:
        db_summary = ClinicalSummary(
            encounter_id=encounter_id,
            patient_ref=patient.patient_ref,
            encounter_ref=encounter.encounter_ref,
            status="draft",
            generation_source=summary_schema.generation_source,
            structured_data=json_str
        )
        db.add(db_summary)

    db.commit()
    db.refresh(db_summary)

    # Record initial or regenerated revision
    next_rev = (len(db_summary.revisions) + 1) if db_summary.revisions else 1
    rev = SummaryRevision(
        summary_id=db_summary.id,
        revision_number=next_rev,
        previous_status=prev_status,
        new_status="draft",
        modified_fields=json.dumps(["regenerated_draft" if prev_status != "none" else "initial_draft"]),
        snapshot_data=json_str,
        change_summary=f"Clinical summary draft generated via {db_summary.generation_source}",
        edited_by="system"
    )
    db.add(rev)
    db.commit()
    db.refresh(db_summary)

    log_audit_event(
        db=db,
        event_type="summary_generated",
        actor="system",
        encounter_id=encounter_id,
        patient_id=encounter.patient_id,
        description=f"Generated clinical summary draft ({db_summary.generation_source})",
        metadata={"source": db_summary.generation_source, "revision": next_rev}
    )

    if encounter.appointment:
        from backend.app.models.appointment import IntakeStatus

        encounter.appointment.intake_status = IntakeStatus.SUMMARY_READY.value
        db.commit()
        db.refresh(db_summary)
        doc_name = encounter.appointment.doctor.user.full_name if encounter.appointment.doctor else "Physician"
        log_audit_event(
            db=db,
            event_type="summary_delivered_to_doctor",
            actor="system",
            encounter_id=encounter_id,
            patient_id=encounter.patient_id,
            description=f"Clinical summary automatically delivered to {doc_name} for {encounter.appointment.appointment_ref}",
            metadata={
                "appointment_id": encounter.appointment.id,
                "doctor_id": encounter.appointment.doctor_id,
            },
        )

    return db_summary


def review_or_amend_summary(
    db: Session,
    encounter_id: int,
    review_req: SummaryReviewRequest
) -> ClinicalSummary:
    db_summary = (
        db.query(ClinicalSummary)
        .filter(ClinicalSummary.encounter_id == encounter_id)
        .first()
    )
    if not db_summary:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Clinical summary for encounter {encounter_id} not found"
        )

    prev_status = db_summary.status
    now = datetime.now(timezone.utc)

    if review_req.action == "review":
        db_summary.status = "reviewed"
        db_summary.reviewed_by = review_req.reviewed_by
        db_summary.reviewed_at = now
        if review_req.clinician_notes:
            db_summary.clinician_notes = review_req.clinician_notes

        # Also update status in structured json
        parsed = json.loads(db_summary.structured_data)
        parsed["summary_status"] = "Reviewed"
        db_summary.structured_data = json.dumps(parsed)

    elif review_req.action == "amend":
        db_summary.status = "amended"
        db_summary.reviewed_by = review_req.reviewed_by
        db_summary.reviewed_at = now
        if review_req.clinician_notes:
            db_summary.clinician_notes = review_req.clinician_notes

        if review_req.amended_summary:
            amended_dict = review_req.amended_summary.model_dump()
            amended_dict["summary_status"] = "Amended"
            db_summary.structured_data = json.dumps(amended_dict)

    rev_num = len(db_summary.revisions) + 1
    revision = SummaryRevision(
        summary_id=db_summary.id,
        revision_number=rev_num,
        previous_status=prev_status,
        new_status=db_summary.status,
        modified_fields=json.dumps([review_req.action]),
        snapshot_data=db_summary.structured_data,
        change_summary=review_req.change_summary or f"Doctor action: {review_req.action}",
        edited_by=review_req.reviewed_by
    )
    db.add(revision)
    db.commit()
    db.refresh(db_summary)

    log_audit_event(
        db=db,
        event_type=f"summary_{db_summary.status}",
        actor="clinician",
        encounter_id=encounter_id,
        patient_id=db_summary.encounter.patient_id if db_summary.encounter else None,
        description=f"Clinical summary {db_summary.status} by {review_req.reviewed_by}",
        metadata={"status": db_summary.status, "reviewer": review_req.reviewed_by, "revision": rev_num}
    )

    return db_summary

