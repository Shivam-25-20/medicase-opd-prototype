"""Receptionist routes: appointments, walk-ins, OPD tokens, token slips, and visit codes."""

from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import CurrentActor, get_client_ip, require_staff_roles
from app.core.config import Settings, get_settings
from app.db.base import utc_now
from app.db.session import get_db
from app.models.hospital import DoctorProfile
from app.models.kiosk import VisitCheckinCode
from app.models.patient import Appointment, Encounter, EncounterStatusHistory
from app.schemas.common import ApiResponse, MetaInfo
from app.schemas.reception import (
    AppointmentCheckInRequest,
    AppointmentCreateRequest,
    AppointmentOut,
    EncounterOut,
    TokenSlipOut,
    VisitCodeOut,
    WalkInCreateRequest,
    WalkInOrCheckInOut,
)
from app.services.audit import record_audit_event
from app.services.kiosk import issue_visit_checkin_code, revoke_visit_checkin_code
from app.services.reception import (
    create_appointment_atomic,
    create_encounter_for_visit,
    serialize_appointment,
    serialize_encounter,
)


router = APIRouter(tags=["Reception & Encounters"])


def _load_encounter(db: Session, encounter_id: int) -> Encounter:
    enc = db.scalar(
        select(Encounter)
        .options(
            joinedload(Encounter.patient),
            joinedload(Encounter.department),
            joinedload(Encounter.doctor).joinedload(DoctorProfile.user),
        )
        .where(Encounter.id == encounter_id)
    )
    if enc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Encounter not found.")
    return enc


@router.get("/appointments", response_model=ApiResponse[list[AppointmentOut]])
def list_appointments(
    department_id: int | None = None,
    doctor_id: int | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    service_date: date | None = None,
    _actor: CurrentActor = Depends(require_staff_roles("receptionist", "triage_nurse", "doctor", "admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[list[AppointmentOut]]:
    """List scheduled appointments with optional department, doctor, date, and status filters."""
    stmt = select(Appointment).options(
        joinedload(Appointment.patient),
        joinedload(Appointment.department),
        joinedload(Appointment.doctor).joinedload(DoctorProfile.user),
    )
    if department_id is not None:
        stmt = stmt.where(Appointment.department_id == department_id)
    if doctor_id is not None:
        stmt = stmt.where(Appointment.doctor_id == doctor_id)
    if status_filter:
        stmt = stmt.where(Appointment.status == status_filter)
    if service_date is not None:
        day_start = datetime(service_date.year, service_date.month, service_date.day, tzinfo=timezone.utc)
        day_end = datetime(service_date.year, service_date.month, service_date.day, 23, 59, 59, tzinfo=timezone.utc)
        stmt = stmt.where(Appointment.start_at >= day_start, Appointment.start_at <= day_end)

    rows = db.scalars(stmt.order_by(Appointment.start_at.asc(), Appointment.id.asc())).all()
    return ApiResponse[list[AppointmentOut]](
        message="Appointments retrieved",
        data=[serialize_appointment(a) for a in rows],
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post("/appointments", response_model=ApiResponse[AppointmentOut], status_code=status.HTTP_201_CREATED)
def book_appointment(
    payload: AppointmentCreateRequest,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("receptionist", "admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[AppointmentOut]:
    """Book an OPD appointment with transaction-level overlap verification."""
    actor_user_id = actor.user.id if actor.user else None
    appt = create_appointment_atomic(
        db,
        payload=payload,
        actor_user_id=actor_user_id,
        actor_role=actor.role,
        ip_address=get_client_ip(request),
    )
    return ApiResponse[AppointmentOut](
        message="Appointment booked",
        data=serialize_appointment(appt),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post("/appointments/{appointment_id}/confirm", response_model=ApiResponse[AppointmentOut])
def confirm_appointment(
    appointment_id: int,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("receptionist", "admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[AppointmentOut]:
    """Confirm a scheduled appointment."""
    appt = db.scalar(
        select(Appointment)
        .options(
            joinedload(Appointment.patient),
            joinedload(Appointment.department),
            joinedload(Appointment.doctor).joinedload(DoctorProfile.user),
        )
        .where(Appointment.id == appointment_id)
    )
    if appt is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found.")
    if appt.status != "scheduled":
        raise HTTPException(status_code=400, detail=f"Cannot confirm appointment in status '{appt.status}'.")

    appt.status = "confirmed"
    record_audit_event(
        db,
        event_type="appointment_confirmed",
        actor_user_id=actor.user.id if actor.user else None,
        actor_role=actor.role,
        target_type="appointment",
        target_id=str(appt.id),
        ip_address=get_client_ip(request),
    )
    db.commit()
    return ApiResponse[AppointmentOut](
        message="Appointment confirmed",
        data=serialize_appointment(appt),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post("/appointments/{appointment_id}/cancel", response_model=ApiResponse[AppointmentOut])
def cancel_appointment(
    appointment_id: int,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("receptionist", "admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[AppointmentOut]:
    """Cancel a scheduled or confirmed appointment."""
    appt = db.scalar(
        select(Appointment)
        .options(
            joinedload(Appointment.patient),
            joinedload(Appointment.department),
            joinedload(Appointment.doctor).joinedload(DoctorProfile.user),
        )
        .where(Appointment.id == appointment_id)
    )
    if appt is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found.")
    if appt.status not in {"scheduled", "confirmed"}:
        raise HTTPException(status_code=400, detail=f"Cannot cancel appointment in status '{appt.status}'.")

    appt.status = "cancelled"
    record_audit_event(
        db,
        event_type="appointment_cancelled",
        actor_user_id=actor.user.id if actor.user else None,
        actor_role=actor.role,
        target_type="appointment",
        target_id=str(appt.id),
        ip_address=get_client_ip(request),
    )
    db.commit()
    return ApiResponse[AppointmentOut](
        message="Appointment cancelled",
        data=serialize_appointment(appt),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post(
    "/appointments/{appointment_id}/check-in",
    response_model=ApiResponse[WalkInOrCheckInOut],
    status_code=status.HTTP_201_CREATED,
)
def check_in_appointment(
    appointment_id: int,
    payload: AppointmentCheckInRequest,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("receptionist", "admin")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[WalkInOrCheckInOut]:
    """Convert an active appointment into an OPD encounter with atomic token and optional visit code."""
    actor_user_id = actor.user.id if actor.user else None
    ip = get_client_ip(request)

    encounter = create_encounter_for_visit(
        db,
        patient_id=0,
        department_id=0,
        doctor_id=None,
        encounter_type="appointment",
        selected_language=payload.selected_language,
        appointment_id=appointment_id,
        actor_user_id=actor_user_id,
        actor_role=actor.role,
        ip_address=ip,
        settings=settings,
    )

    visit_code_out: VisitCodeOut | None = None
    if payload.issue_visit_code:
        visit_code_out = issue_visit_checkin_code(
            db,
            encounter=encounter,
            actor_user_id=actor_user_id,
            actor_role=actor.role,
            ip_address=ip,
            settings=settings,
        )

    db.commit()
    loaded_enc = _load_encounter(db, encounter.id)
    return ApiResponse[WalkInOrCheckInOut](
        message="Appointment checked in",
        data=WalkInOrCheckInOut(
            encounter=serialize_encounter(loaded_enc),
            visit_code_details=visit_code_out,
        ),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post(
    "/encounters/walk-in",
    response_model=ApiResponse[WalkInOrCheckInOut],
    status_code=status.HTTP_201_CREATED,
)
def register_walk_in(
    payload: WalkInCreateRequest,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("receptionist", "admin")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[WalkInOrCheckInOut]:
    """Create a walk-in OPD encounter, generate an atomic OPD token, and issue a visit code."""
    actor_user_id = actor.user.id if actor.user else None
    ip = get_client_ip(request)

    encounter = create_encounter_for_visit(
        db,
        patient_id=payload.patient_id,
        department_id=payload.department_id,
        doctor_id=payload.doctor_id,
        encounter_type="walk_in",
        selected_language=payload.selected_language,
        appointment_id=None,
        actor_user_id=actor_user_id,
        actor_role=actor.role,
        ip_address=ip,
        settings=settings,
    )

    visit_code_out: VisitCodeOut | None = None
    if payload.issue_visit_code:
        visit_code_out = issue_visit_checkin_code(
            db,
            encounter=encounter,
            actor_user_id=actor_user_id,
            actor_role=actor.role,
            ip_address=ip,
            settings=settings,
        )

    db.commit()
    loaded_enc = _load_encounter(db, encounter.id)
    return ApiResponse[WalkInOrCheckInOut](
        message="Walk-in encounter registered",
        data=WalkInOrCheckInOut(
            encounter=serialize_encounter(loaded_enc),
            visit_code_details=visit_code_out,
        ),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.get("/encounters", response_model=ApiResponse[list[EncounterOut]])
def list_encounters(
    service_date: date | None = None,
    department_id: int | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    _actor: CurrentActor = Depends(require_staff_roles("receptionist", "triage_nurse", "doctor", "admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[list[EncounterOut]]:
    """List encounters for reception queue monitoring and staff dashboards."""
    stmt = select(Encounter).options(
        joinedload(Encounter.patient),
        joinedload(Encounter.department),
        joinedload(Encounter.doctor).joinedload(DoctorProfile.user),
    )
    if service_date is not None:
        stmt = stmt.where(Encounter.service_date == service_date)
    if department_id is not None:
        stmt = stmt.where(Encounter.department_id == department_id)
    if status_filter:
        stmt = stmt.where(Encounter.status == status_filter)

    rows = db.scalars(stmt.order_by(Encounter.created_at.desc(), Encounter.id.desc()).limit(200)).all()
    return ApiResponse[list[EncounterOut]](
        message="Encounters retrieved",
        data=[serialize_encounter(enc) for enc in rows],
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.get("/encounters/{encounter_id}/token-slip", response_model=ApiResponse[TokenSlipOut])
def get_token_slip(
    encounter_id: int,
    _actor: CurrentActor = Depends(require_staff_roles("receptionist", "admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[TokenSlipOut]:
    """Return printable token slip metadata for an encounter."""
    enc = _load_encounter(db, encounter_id)
    now = utc_now()
    active_code = db.scalar(
        select(VisitCheckinCode)
        .where(
            VisitCheckinCode.encounter_id == enc.id,
            VisitCheckinCode.redeemed_at.is_(None),
            VisitCheckinCode.revoked_at.is_(None),
            VisitCheckinCode.expires_at > now,
        )
        .order_by(VisitCheckinCode.created_at.desc())
    )
    room = (
        enc.doctor.consultation_room
        if enc.doctor and enc.doctor.consultation_room
        else enc.department.room_number
    )
    slip = TokenSlipOut(
        hospital_name="MediCase General Hospital OPD (Academic Prototype)",
        academic_disclaimer="Educational prototype only. Synthetic patient workflow; not for clinical emergencies.",
        encounter_id=enc.id,
        encounter_code=enc.encounter_code,
        token_display=enc.token_display,
        service_date=enc.service_date,
        department_name=enc.department.name,
        department_name_hi=enc.department.name_hi,
        room_number=room,
        doctor_name=enc.doctor.user.full_name if enc.doctor and enc.doctor.user else None,
        patient_uhid=enc.patient.uhid,
        patient_name=enc.patient.full_name,
        has_active_visit_code=active_code is not None,
        visit_code_expires_at=active_code.expires_at if active_code else None,
        instructions_en="Enter your single-use visit code or scan the QR at the OPD kiosk within 10 minutes.",
        instructions_hi="कृपया 10 मिनट के भीतर ओपीडी कियोस्क पर अपना एकल-उपयोग विज़िट कोड दर्ज करें या क्यूआर स्कैन करें।",
    )
    return ApiResponse[TokenSlipOut](
        message="Token slip retrieved",
        data=slip,
        meta=MetaInfo(timestamp=now),
    )


@router.post(
    "/encounters/{encounter_id}/visit-code",
    response_model=ApiResponse[VisitCodeOut],
    status_code=status.HTTP_201_CREATED,
)
def issue_new_visit_code(
    encounter_id: int,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("receptionist", "admin")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[VisitCodeOut]:
    """Issue a fresh single-use visit code and QR token (revoking any previous active code)."""
    enc = db.get(Encounter, encounter_id)
    if enc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Encounter not found.")

    out = issue_visit_checkin_code(
        db,
        encounter=enc,
        actor_user_id=actor.user.id if actor.user else None,
        actor_role=actor.role,
        ip_address=get_client_ip(request),
        settings=settings,
    )
    db.commit()
    return ApiResponse[VisitCodeOut](
        message="Visit check-in code issued",
        data=out,
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post("/visit-codes/{visit_code_id}/revoke", response_model=ApiResponse[dict[str, bool]])
def revoke_visit_code_endpoint(
    visit_code_id: int,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("receptionist", "admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[dict[str, bool]]:
    """Revoke a visit check-in code."""
    revoke_visit_checkin_code(
        db,
        visit_code_id=visit_code_id,
        actor_user_id=actor.user.id if actor.user else None,
        actor_role=actor.role,
        ip_address=get_client_ip(request),
    )
    return ApiResponse[dict[str, bool]](
        message="Visit code revoked",
        data={"revoked": True},
        meta=MetaInfo(timestamp=utc_now()),
    )
