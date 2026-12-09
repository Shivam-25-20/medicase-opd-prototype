from datetime import date
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, Request, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.app.api.deps import get_client_ip, require_reception
from backend.app.db.database import get_db
from backend.app.models.user import User
from backend.app.schemas.common import APIResponse
from backend.app.schemas.reception import (
    KioskVisitCodeIssueOut,
    ReceptionAppointmentCreateRequest,
    ReceptionQueueRow,
    WalkInPatientCreateRequest,
    WalkInPatientOut,
)
from backend.app.services.reception_service import (
    create_reception_appointment,
    issue_kiosk_code_for_appointment,
    list_reception_queue,
    register_walkin_patient,
    revoke_kiosk_code,
    search_patients_for_reception,
)

router = APIRouter()


class ReceptionAppointmentCreateOut(BaseModel):
    appointment_id: int
    kiosk_code_slip: Optional[KioskVisitCodeIssueOut] = None


@router.get("/patients", response_model=APIResponse[List[WalkInPatientOut]])
def reception_search_patients(
    q: Optional[str] = Query(default=None),
    _reception_user: User = Depends(require_reception),
    db: Session = Depends(get_db),
):
    rows = search_patients_for_reception(db, query_str=q)
    return APIResponse(success=True, message="Synthetic patients retrieved", data=rows)


@router.post(
    "/patients/walkin",
    response_model=APIResponse[WalkInPatientOut],
    status_code=status.HTTP_201_CREATED,
)
def reception_register_walkin(
    req: WalkInPatientCreateRequest,
    request: Request,
    reception_user: User = Depends(require_reception),
    db: Session = Depends(get_db),
):
    out = register_walkin_patient(
        db=db,
        req=req,
        reception_user=reception_user,
        client_ip=get_client_ip(request),
    )
    return APIResponse(
        success=True,
        message="Walk-in patient registered with temporary portal password",
        data=out,
    )


@router.get("/appointments", response_model=APIResponse[List[ReceptionQueueRow]])
def reception_list_appointments(
    target_date: Optional[date] = Query(default=None, alias="date"),
    _reception_user: User = Depends(require_reception),
    db: Session = Depends(get_db),
):
    rows = list_reception_queue(db, target_date=target_date)
    return APIResponse(success=True, message="Reception queue retrieved", data=rows)


@router.post(
    "/appointments",
    response_model=APIResponse[ReceptionAppointmentCreateOut],
    status_code=status.HTTP_201_CREATED,
)
def reception_book_appointment(
    req: ReceptionAppointmentCreateRequest,
    request: Request,
    reception_user: User = Depends(require_reception),
    db: Session = Depends(get_db),
):
    res = create_reception_appointment(
        db=db,
        req=req,
        reception_user=reception_user,
        client_ip=get_client_ip(request),
    )
    return APIResponse(
        success=True,
        message="Reception appointment scheduled",
        data=ReceptionAppointmentCreateOut(
            appointment_id=res["appointment_id"],
            kiosk_code_slip=res["kiosk_code_slip"],
        ),
    )


@router.post(
    "/appointments/{appointment_id}/kiosk-code",
    response_model=APIResponse[KioskVisitCodeIssueOut],
)
def reception_issue_kiosk_code(
    appointment_id: int,
    request: Request,
    reception_user: User = Depends(require_reception),
    db: Session = Depends(get_db),
):
    slip = issue_kiosk_code_for_appointment(
        db=db,
        appointment_id=appointment_id,
        reception_user=reception_user,
        client_ip=get_client_ip(request),
    )
    return APIResponse(success=True, message="Single-use kiosk code issued", data=slip)


@router.post("/kiosk-codes/{code_id}/revoke", response_model=APIResponse[dict])
def reception_revoke_kiosk_code(
    code_id: int,
    request: Request,
    reception_user: User = Depends(require_reception),
    db: Session = Depends(get_db),
):
    revoke_kiosk_code(
        db=db,
        code_id=code_id,
        reception_user=reception_user,
        client_ip=get_client_ip(request),
    )
    return APIResponse(
        success=True,
        message="Kiosk code revoked",
        data={"revoked_code_id": code_id},
    )
