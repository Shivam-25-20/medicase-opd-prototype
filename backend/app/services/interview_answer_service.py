import json
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from backend.app.models.interview import InterviewAnswer
from backend.app.models.encounter import Encounter
from backend.app.schemas.interview import (
    InterviewAnswerCreate,
    RedFlagEvaluationResult,
)
from backend.app.rules.red_flags import evaluate_answers_for_red_flags
from backend.app.core.audit import log_audit_event


def save_interview_answers(
    db: Session,
    encounter_id: int,
    answers_in: List[InterviewAnswerCreate],
    cleared_question_ids: Optional[List[str]] = None,
) -> Tuple[List[InterviewAnswer], RedFlagEvaluationResult]:
    encounter = db.query(Encounter).filter(Encounter.id == encounter_id).first()
    if not encounter:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Encounter ID {encounter_id} not found"
        )

    if cleared_question_ids:
        db.query(InterviewAnswer).filter(
            InterviewAnswer.encounter_id == encounter_id,
            InterviewAnswer.question_id.in_(cleared_question_ids),
        ).delete(synchronize_session=False)

    saved_answers: List[InterviewAnswer] = []

    for ans_data in answers_in:
        # Check if answer for this question already exists in this encounter; if so, update
        existing = (
            db.query(InterviewAnswer)
            .filter(
                InterviewAnswer.encounter_id == encounter_id,
                InterviewAnswer.question_id == ans_data.question_id
            )
            .first()
        )

        if existing:
            existing.answer_value = ans_data.answer_value
            existing.input_method = ans_data.input_method
            existing.confidence_score = ans_data.confidence_score
            existing.question_text_en = ans_data.question_text_en
            existing.question_text_hi = ans_data.question_text_hi
            saved_answers.append(existing)
        else:
            new_ans = InterviewAnswer(
                encounter_id=encounter_id,
                section=ans_data.section,
                question_id=ans_data.question_id,
                question_text_en=ans_data.question_text_en,
                question_text_hi=ans_data.question_text_hi,
                answer_value=ans_data.answer_value,
                input_method=ans_data.input_method,
                confidence_score=ans_data.confidence_score
            )
            db.add(new_ans)
            saved_answers.append(new_ans)

    db.commit()

    # Query all current answers for this encounter to evaluate red flags holistically
    all_current_answers = (
        db.query(InterviewAnswer)
        .filter(InterviewAnswer.encounter_id == encounter_id)
        .all()
    )

    answers_dicts = [
        {
            "question_id": a.question_id,
            "section": a.section,
            "answer_value": a.answer_value
        }
        for a in all_current_answers
    ]

    red_flag_result = evaluate_answers_for_red_flags(answers_dicts)

    if red_flag_result.has_red_flags:
        encounter.has_red_flags = True
        alerts_data = [a.model_dump() for a in red_flag_result.alerts]
        encounter.red_flag_details = json.dumps(alerts_data)
        db.commit()

        log_audit_event(
            db=db,
            event_type="red_flag_triggered",
            actor="system",
            encounter_id=encounter.id,
            patient_id=encounter.patient_id,
            description=f"Emergency red flag triggered: {[a.rule_id for a in red_flag_result.alerts]}",
            metadata={"alerts_count": len(red_flag_result.alerts)}
        )
    else:
        encounter.has_red_flags = False
        encounter.red_flag_details = None
        db.commit()

    log_audit_event(
        db=db,
        event_type="interview_answers_saved",
        actor="patient",
        encounter_id=encounter.id,
        patient_id=encounter.patient_id,
        description=f"Saved {len(answers_in)} interview answers",
        metadata={"count": len(answers_in)}
    )

    return saved_answers, red_flag_result


def get_encounter_answers(db: Session, encounter_id: int) -> List[InterviewAnswer]:
    return (
        db.query(InterviewAnswer)
        .filter(InterviewAnswer.encounter_id == encounter_id)
        .order_by(InterviewAnswer.id.asc())
        .all()
    )

