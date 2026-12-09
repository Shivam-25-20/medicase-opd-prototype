from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from backend.app.api.deps import KioskSessionContext, get_client_ip, get_kiosk_session
from backend.app.db.database import get_db
from backend.app.models.appointment import Appointment
from backend.app.models.encounter import Encounter
from backend.app.schemas.common import APIResponse
from backend.app.schemas.kiosk import IntakeSessionOut, KioskRedeemRequest
from backend.app.schemas.patient import PatientCreate
from backend.app.services.kiosk_service import (
    _serialize_intake_session,
    redeem_kiosk_code,
    start_standalone_kiosk_session,
)

router = APIRouter()


@router.post("/standalone", response_model=APIResponse[IntakeSessionOut], status_code=status.HTTP_201_CREATED)
def standalone_kiosk_checkin(
    patient_in: PatientCreate,
    request: Request,
    db: Session = Depends(get_db),
):
    session_info = start_standalone_kiosk_session(db, patient_in, client_ip=get_client_ip(request))
    return APIResponse(
        success=True,
        message="Standalone walk-in kiosk demo session initialized.",
        data=session_info,
    )


@router.post("/redeem", response_model=APIResponse[IntakeSessionOut])
def redeem_kiosk_checkin_code(
    req: KioskRedeemRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    session_info = redeem_kiosk_code(db, req, client_ip=get_client_ip(request))
    return APIResponse(
        success=True,
        message="Single-use kiosk code redeemed. Hospital kiosk session initialized.",
        data=session_info,
    )


@router.get("/session", response_model=APIResponse[IntakeSessionOut])
def get_active_kiosk_session(
    kiosk_ctx: KioskSessionContext = Depends(get_kiosk_session),
    db: Session = Depends(get_db),
):
    enc = db.query(Encounter).filter(Encounter.id == kiosk_ctx.encounter_id).first()
    if not enc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Kiosk session encounter record no longer exists.",
        )
    appt = (
        db.query(Appointment).filter(Appointment.id == kiosk_ctx.appointment_id).first()
        if kiosk_ctx.appointment_id and kiosk_ctx.appointment_id > 0
        else None
    )
    if kiosk_ctx.appointment_id and kiosk_ctx.appointment_id > 0 and not appt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Kiosk session appointment record no longer exists.",
        )
    return APIResponse(
        success=True,
        message="Active kiosk session retrieved",
        data=_serialize_intake_session(
            db,
            appt,
            enc,
            session_mode="kiosk_code" if appt else "kiosk_standalone",
            kiosk_token=None,
        ),
    )
