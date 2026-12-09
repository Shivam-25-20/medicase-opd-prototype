from typing import List, Dict, Any
from fastapi import APIRouter, Depends, Query, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from backend.app.api.deps import bearer_scheme, enforce_encounter_scope_if_present
from backend.app.db.database import get_db
from backend.app.schemas.common import APIResponse
from backend.app.schemas.interview import (
    InterviewBatchSubmit,
    InterviewAnswerResponse,
    RedFlagEvaluationResult,
)
from backend.app.services.interview_service import get_interview_flow
from backend.app.services.interview_answer_service import (
    save_interview_answers,
    get_encounter_answers,
)

router = APIRouter()


@router.get("/flow", response_model=APIResponse[List[Dict[str, Any]]])
def get_flow(
    language: str = Query(default="en")
):
    flow = get_interview_flow(language=language)
    return APIResponse(
        success=True,
        message="Interview question flow retrieved",
        data=flow
    )


@router.post("/answers", response_model=APIResponse[Dict[str, Any]], status_code=status.HTTP_201_CREATED)
def submit_answers(
    batch_in: InterviewBatchSubmit,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db)
):
    enforce_encounter_scope_if_present(db, batch_in.encounter_id, credentials)
    saved, red_flag_result = save_interview_answers(
        db=db,
        encounter_id=batch_in.encounter_id,
        answers_in=batch_in.answers,
        cleared_question_ids=batch_in.cleared_question_ids,
    )
    return APIResponse(
        success=True,
        message="Answers saved successfully and emergency rules evaluated",
        data={
            "saved_count": len(saved),
            "red_flag_evaluation": red_flag_result.model_dump(),
            "answers": [InterviewAnswerResponse.model_validate(a).model_dump() for a in saved]
        }
    )


@router.get("/encounters/{encounter_id}/answers", response_model=APIResponse[List[InterviewAnswerResponse]])
def get_answers_for_encounter(
    encounter_id: int,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db)
):
    enforce_encounter_scope_if_present(db, encounter_id, credentials)
    answers = get_encounter_answers(db, encounter_id)
    return APIResponse(
        success=True,
        message="Encounter answers retrieved",
        data=[InterviewAnswerResponse.model_validate(a) for a in answers]
    )

