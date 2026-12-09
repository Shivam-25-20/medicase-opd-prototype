from datetime import date
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from backend.app.api.deps import (
    get_client_ip,
    require_approved_doctor,
    require_patient,
    require_roles,
)
from backend.app.db.database import get_db
from backend.app.models.appointment import (
    Appointment,
    AppointmentStatus,
    AvailabilityRule,
    BookingChannel,
    IntakeStatus,
)
from backend.app.models.user import DoctorProfile, User, UserRole
from backend.app.schemas.appointment import (
    AppointmentBookRequest,
    AppointmentOut,
    AvailabilityRuleCreate,
    AvailabilityRuleOut,
    DoctorPublicOut,
    QueueBoardItem,
    SlotItem,
)
from backend.app.schemas.common import APIResponse
from backend.app.schemas.kiosk import IntakeSessionOut
from backend.app.schemas.reception import KioskVisitCodeIssueOut
from backend.app.services.kiosk_service import start_online_appointment_intake
from backend.app.services.appointment_service import (
    book_appointment_slot,
    cancel_appointment,
    create_availability_rule,
    generate_slots_for_doctor,
    get_public_queue_board,
    list_approved_doctors,
    serialize_appointment,
)
from backend.app.services.reception_service import issue_kiosk_code_for_appointment

router = APIRouter()


@router.get("/doctors", response_model=APIResponse[List[DoctorPublicOut]])
def get_public_doctors(
    specialty_id: Optional[int] = Query(default=None),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    doctors = list_approved_doctors(db, specialty_id=specialty_id, search=search)
    return APIResponse(success=True, message="Approved doctors retrieved", data=doctors)


@router.get("/queue-board", response_model=APIResponse[List[QueueBoardItem]])
def get_waiting_room_board(
    target_date: Optional[date] = Query(default=None, alias="date"),
    db: Session = Depends(get_db),
):
    items = get_public_queue_board(db, target_date=target_date)
    return APIResponse(success=True, message="Anonymized waiting-room queue board retrieved", data=items)


@router.get("/doctors/my/availability", response_model=APIResponse[List[AvailabilityRuleOut]])
def get_my_availability(
    doctor: DoctorProfile = Depends(require_approved_doctor),
    db: Session = Depends(get_db),
):
    rules = (
        db.query(AvailabilityRule)
        .filter(AvailabilityRule.doctor_id == doctor.id)
        .order_by(AvailabilityRule.day_of_week.asc(), AvailabilityRule.start_time.asc())
        .all()
    )
    return APIResponse(
        success=True,
        message="Doctor availability rules retrieved",
        data=[AvailabilityRuleOut.model_validate(r) for r in rules],
    )


@router.post(
    "/doctors/my/availability",
    response_model=APIResponse[AvailabilityRuleOut],
    status_code=status.HTTP_201_CREATED,
)
def add_my_availability(
    rule_in: AvailabilityRuleCreate,
    doctor: DoctorProfile = Depends(require_approved_doctor),
    db: Session = Depends(get_db),
):
    rule = create_availability_rule(db, doctor, rule_in)
    return APIResponse(
        success=True,
        message="Availability rule added",
        data=AvailabilityRuleOut.model_validate(rule),
    )


@router.patch(
    "/doctors/my/availability/{rule_id}/toggle",
    response_model=APIResponse[AvailabilityRuleOut],
)
def toggle_my_availability(
    rule_id: int,
    doctor: DoctorProfile = Depends(require_approved_doctor),
    db: Session = Depends(get_db),
):
    rule = (
        db.query(AvailabilityRule)
        .filter(AvailabilityRule.id == rule_id, AvailabilityRule.doctor_id == doctor.id)
        .first()
    )
    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Availability rule not found.")
    rule.is_active = not rule.is_active
    db.commit()
    db.refresh(rule)
    return APIResponse(
        success=True,
        message="Availability rule updated",
        data=AvailabilityRuleOut.model_validate(rule),
    )


@router.delete("/doctors/my/availability/{rule_id}", response_model=APIResponse[dict])
def delete_my_availability(
    rule_id: int,
    doctor: DoctorProfile = Depends(require_approved_doctor),
    db: Session = Depends(get_db),
):
    rule = (
        db.query(AvailabilityRule)
        .filter(AvailabilityRule.id == rule_id, AvailabilityRule.doctor_id == doctor.id)
        .first()
    )
    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Availability rule not found.")
    db.delete(rule)
    db.commit()
    return APIResponse(
        success=True,
        message="Availability rule deleted",
        data={"deleted_id": rule_id},
    )


@router.get("/doctors/{doctor_id}/slots", response_model=APIResponse[List[SlotItem]])
def get_doctor_slots(
    doctor_id: int,
    target_date: date = Query(..., alias="date"),
    db: Session = Depends(get_db),
):
    slots = generate_slots_for_doctor(db, doctor_id=doctor_id, target_date=target_date)
    return APIResponse(success=True, message="Doctor slots generated", data=slots)


@router.post("/book", response_model=APIResponse[AppointmentOut], status_code=status.HTTP_201_CREATED)
def book_online_appointment(
    req: AppointmentBookRequest,
    request: Request,
    current_user: User = Depends(require_patient),
    db: Session = Depends(get_db),
):
    if not current_user.patient_profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient profile not found.")
    appt = book_appointment_slot(
        db=db,
        patient=current_user.patient_profile,
        doctor_id=req.doctor_id,
        target_date=req.date,
        start_time_str=req.start_time,
        reason=req.reason or "",
        booking_channel=BookingChannel.ONLINE.value,
        booked_by_user=current_user,
        client_ip=get_client_ip(request),
    )
    kiosk_slip = None
    if req.issue_kiosk_code:
        kiosk_slip = issue_kiosk_code_for_appointment(
            db=db,
            appointment_id=appt.id,
            reception_user=current_user,
            client_ip=get_client_ip(request),
        )
        db.refresh(appt)
    return APIResponse(
        success=True,
        message="Appointment booked successfully",
        data=serialize_appointment(appt, issued_kiosk_slip=kiosk_slip),
    )


@router.post("/{appointment_id}/kiosk-code", response_model=APIResponse[KioskVisitCodeIssueOut])
def patient_issue_kiosk_code(
    appointment_id: int,
    request: Request,
    current_user: User = Depends(require_patient),
    db: Session = Depends(get_db),
):
    if not current_user.patient_profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient profile not found.")
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found.")
    if appt.patient_id != current_user.patient_profile.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only generate kiosk check-in codes for your own appointments.",
        )
    if appt.status in (AppointmentStatus.CANCELLED.value, AppointmentStatus.COMPLETED.value):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot generate a kiosk check-in code for a cancelled or completed appointment.",
        )
    if appt.intake_status == IntakeStatus.SUMMARY_READY.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Clinical intake summary is already completed for this appointment.",
        )
    slip = issue_kiosk_code_for_appointment(
        db=db,
        appointment_id=appt.id,
        reception_user=current_user,
        client_ip=get_client_ip(request),
    )
    return APIResponse(
        success=True,
        message="Single-use Hospital Digital Machine check-in code issued",
        data=slip,
    )


@router.get("/my", response_model=APIResponse[List[AppointmentOut]])
def list_my_appointments(
    current_user: User = Depends(require_patient),
    db: Session = Depends(get_db),
):
    if not current_user.patient_profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient profile not found.")
    rows = (
        db.query(Appointment)
        .filter(Appointment.patient_id == current_user.patient_profile.id)
        .order_by(Appointment.date.desc(), Appointment.start_time.desc())
        .all()
    )
    return APIResponse(
        success=True,
        message="Patient appointments retrieved",
        data=[serialize_appointment(a) for a in rows],
    )


@router.post("/{appointment_id}/cancel", response_model=APIResponse[AppointmentOut])
def cancel_existing_appointment(
    appointment_id: int,
    request: Request,
    current_user: User = Depends(
        require_roles([UserRole.PATIENT.value, UserRole.RECEPTION.value, UserRole.SUPERADMIN.value])
    ),
    db: Session = Depends(get_db),
):
    appt = cancel_appointment(
        db=db,
        appointment_id=appointment_id,
        acting_user=current_user,
        client_ip=get_client_ip(request),
    )
    return APIResponse(
        success=True,
        message="Appointment cancelled",
        data=serialize_appointment(appt),
    )


@router.post("/{appointment_id}/start-intake", response_model=APIResponse[IntakeSessionOut])
def start_online_intake(
    appointment_id: int,
    request: Request,
    language: Optional[str] = Query(default=None),
    current_user: User = Depends(require_patient),
    db: Session = Depends(get_db),
):
    session_info = start_online_appointment_intake(
        db=db,
        appointment_id=appointment_id,
        current_user=current_user,
        preferred_language=language,
        client_ip=get_client_ip(request),
    )
    return APIResponse(
        success=True,
        message="Pre-visit online intake session initialized",
        data=session_info,
    )
