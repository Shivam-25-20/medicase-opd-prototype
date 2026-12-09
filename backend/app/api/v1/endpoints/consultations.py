from datetime import date
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from backend.app.api.deps import get_client_ip, get_current_user, require_approved_doctor, require_roles
from backend.app.db.database import get_db
from backend.app.models.user import DoctorProfile, User, UserRole
from backend.app.schemas.common import APIResponse
from backend.app.schemas.consultation import DoctorQueueRow
from backend.app.schemas.vitals import VitalsIn, VitalsOut
from backend.app.services.consultation_service import (
    complete_doctor_consultation,
    get_appointment_vitals,
    get_doctor_consultation_queue,
    start_doctor_consultation,
    upsert_appointment_vitals,
)

router = APIRouter()


@router.get("/doctor/queue", response_model=APIResponse[List[DoctorQueueRow]])
def doctor_consultation_queue(
    target_date: Optional[date] = Query(default=None, alias="date"),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    intake_status: Optional[str] = Query(default=None),
    has_red_flags: Optional[bool] = Query(default=None),
    search: Optional[str] = Query(default=None),
    doctor: DoctorProfile = Depends(require_approved_doctor),
    db: Session = Depends(get_db),
):
    rows = get_doctor_consultation_queue(
        db=db,
        doctor=doctor,
        target_date=target_date,
        status_filter=status_filter,
        intake_status=intake_status,
        has_red_flags=has_red_flags,
        search=search,
    )
    return APIResponse(
        success=True,
        message="Assigned doctor consultation queue retrieved",
        data=rows,
    )


@router.post("/{appointment_id}/start", response_model=APIResponse[DoctorQueueRow])
def start_consultation_endpoint(
    appointment_id: int,
    request: Request,
    doctor: DoctorProfile = Depends(require_approved_doctor),
    db: Session = Depends(get_db),
):
    row = start_doctor_consultation(
        db=db,
        doctor=doctor,
        appointment_id=appointment_id,
        acting_user=doctor.user,
        client_ip=get_client_ip(request),
    )
    return APIResponse(success=True, message="Consultation started", data=row)


@router.post("/{appointment_id}/complete", response_model=APIResponse[DoctorQueueRow])
def complete_consultation_endpoint(
    appointment_id: int,
    request: Request,
    doctor: DoctorProfile = Depends(require_approved_doctor),
    db: Session = Depends(get_db),
):
    row = complete_doctor_consultation(
        db=db,
        doctor=doctor,
        appointment_id=appointment_id,
        acting_user=doctor.user,
        client_ip=get_client_ip(request),
    )
    return APIResponse(success=True, message="Consultation completed", data=row)


@router.get("/{appointment_id}/vitals", response_model=APIResponse[Optional[VitalsOut]])
def read_appointment_vitals(
    appointment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    vitals = get_appointment_vitals(db=db, appointment_id=appointment_id, current_user=current_user)
    return APIResponse(success=True, message="Appointment vitals retrieved", data=vitals)


@router.put("/{appointment_id}/vitals", response_model=APIResponse[VitalsOut])
def save_appointment_vitals(
    appointment_id: int,
    vitals_in: VitalsIn,
    request: Request,
    current_user: User = Depends(
        require_roles([UserRole.DOCTOR.value, UserRole.RECEPTION.value, UserRole.SUPERADMIN.value])
    ),
    db: Session = Depends(get_db),
):
    vitals = upsert_appointment_vitals(
        db=db,
        appointment_id=appointment_id,
        vitals_in=vitals_in,
        current_user=current_user,
        client_ip=get_client_ip(request),
    )
    return APIResponse(success=True, message="OPD vitals recorded", data=vitals)
