from datetime import date, datetime, time, timedelta, timezone
import random
import re
from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

try:
    from zoneinfo import ZoneInfo

    OPD_TIMEZONE = ZoneInfo("Asia/Kolkata")
except Exception:
    OPD_TIMEZONE = timezone(timedelta(hours=5, minutes=30))


def _opd_now() -> datetime:
    return datetime.now(OPD_TIMEZONE)


def _opd_today() -> date:
    return _opd_now().date()

from backend.app.core.audit import log_audit_event
from backend.app.models.appointment import (
    Appointment,
    AppointmentStatus,
    AvailabilityRule,
    BookingChannel,
    IntakeStatus,
)
from backend.app.models.patient import Patient
from backend.app.models.user import DoctorProfile, User
from backend.app.schemas.appointment import (
    AppointmentOut,
    AvailabilityRuleCreate,
    DoctorPublicOut,
    QueueBoardItem,
    SlotItem,
)
from backend.app.schemas.reception import KioskVisitCodeIssueOut

ALLOWED_SLOT_DURATIONS = {15, 20, 30, 45, 60}
MAX_BOOKING_DAYS_AHEAD = 60


def serialize_appointment(
    appt: Appointment,
    issued_kiosk_slip: Optional[KioskVisitCodeIssueOut] = None,
) -> AppointmentOut:
    now_utc = datetime.now(timezone.utc)
    active_hint: Optional[str] = None
    for vc in appt.kiosk_codes:
        exp = vc.expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        if not vc.is_revoked and vc.redeemed_at is None and exp > now_utc:
            active_hint = vc.code_hint
            break

    return AppointmentOut(
        id=appt.id,
        appointment_ref=appt.appointment_ref,
        patient_id=appt.patient_id,
        patient_ref=appt.patient.patient_ref,
        patient_name=appt.patient.full_name,
        doctor_id=appt.doctor_id,
        doctor_name=appt.doctor.user.full_name,
        specialty_name=appt.doctor.specialty.name if appt.doctor.specialty else None,
        room_number=appt.doctor.room_number,
        booking_channel=appt.booking_channel,
        date=appt.date,
        start_time=appt.start_time.strftime("%H:%M"),
        end_time=appt.end_time.strftime("%H:%M"),
        status=appt.status,
        intake_status=appt.intake_status,
        token_number=appt.token_number,
        reason=appt.reason,
        encounter_id=appt.encounter.id if appt.encounter else None,
        prescription_id=appt.prescription.id if appt.prescription else None,
        prescription_status=appt.prescription.status if appt.prescription else None,
        has_red_flags=bool(appt.encounter.has_red_flags) if appt.encounter else False,
        active_kiosk_code_hint=active_hint,
        issued_kiosk_slip=issued_kiosk_slip,
        created_at=appt.created_at,
    )


def list_approved_doctors(
    db: Session,
    specialty_id: Optional[int] = None,
    search: Optional[str] = None,
) -> List[DoctorPublicOut]:
    query = (
        db.query(DoctorProfile)
        .join(User, DoctorProfile.user_id == User.id)
        .filter(DoctorProfile.is_approved.is_(True), User.is_active.is_(True))
    )
    if specialty_id is not None:
        query = query.filter(DoctorProfile.specialty_id == specialty_id)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(User.full_name.ilike(term) | DoctorProfile.qualification.ilike(term))

    doctors = query.order_by(User.full_name.asc()).all()
    return [
        DoctorPublicOut(
            id=d.id,
            user_id=d.user_id,
            full_name=d.user.full_name,
            specialty_id=d.specialty_id,
            specialty_name=d.specialty.name if d.specialty else None,
            qualification=d.qualification,
            experience_years=d.experience_years,
            fees=d.fees,
            room_number=d.room_number,
            bio=d.bio,
        )
        for d in doctors
    ]


def create_availability_rule(
    db: Session,
    doctor: DoctorProfile,
    rule_in: AvailabilityRuleCreate,
) -> AvailabilityRule:
    if not doctor.is_approved:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Doctor profile must be approved before configuring availability.",
        )
    if rule_in.slot_duration_mins not in ALLOWED_SLOT_DURATIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Slot duration must be one of {sorted(ALLOWED_SLOT_DURATIONS)} minutes.",
        )
    if rule_in.start_time >= rule_in.end_time:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="End time must be strictly after start time.",
        )

    total_minutes = (rule_in.end_time.hour * 60 + rule_in.end_time.minute) - (
        rule_in.start_time.hour * 60 + rule_in.start_time.minute
    )
    if total_minutes < rule_in.slot_duration_mins:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Window ({total_minutes} mins) is too short for {rule_in.slot_duration_mins}-min slot.",
        )

    overlapping = (
        db.query(AvailabilityRule)
        .filter(
            AvailabilityRule.doctor_id == doctor.id,
            AvailabilityRule.day_of_week == rule_in.day_of_week,
            AvailabilityRule.start_time < rule_in.end_time,
            AvailabilityRule.end_time > rule_in.start_time,
        )
        .first()
    )
    if overlapping:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Schedule overlaps with an existing availability rule for this day.",
        )

    rule = AvailabilityRule(
        doctor_id=doctor.id,
        day_of_week=rule_in.day_of_week,
        start_time=rule_in.start_time,
        end_time=rule_in.end_time,
        slot_duration_mins=rule_in.slot_duration_mins,
        is_active=True,
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


def generate_slots_for_doctor(
    db: Session,
    doctor_id: int,
    target_date: date,
) -> List[SlotItem]:
    doctor = (
        db.query(DoctorProfile)
        .join(User, DoctorProfile.user_id == User.id)
        .filter(
            DoctorProfile.id == doctor_id,
            DoctorProfile.is_approved.is_(True),
            User.is_active.is_(True),
        )
        .first()
    )
    if not doctor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Approved active doctor not found.",
        )

    today = _opd_today()
    if target_date < today:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot query slots for a past date.",
        )
    if target_date > today + timedelta(days=MAX_BOOKING_DAYS_AHEAD):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Bookings are limited to {MAX_BOOKING_DAYS_AHEAD} days in advance.",
        )

    rules = (
        db.query(AvailabilityRule)
        .filter(
            AvailabilityRule.doctor_id == doctor.id,
            AvailabilityRule.day_of_week == target_date.weekday(),
            AvailabilityRule.is_active.is_(True),
        )
        .order_by(AvailabilityRule.start_time.asc())
        .all()
    )
    if not rules:
        return []

    active_appts = (
        db.query(Appointment)
        .filter(
            Appointment.doctor_id == doctor.id,
            Appointment.date == target_date,
            Appointment.status != AppointmentStatus.CANCELLED.value,
        )
        .all()
    )

    now_local = _opd_now()
    current_time = now_local.time()
    slots: List[SlotItem] = []

    for rule in rules:
        delta = timedelta(minutes=rule.slot_duration_mins)
        cursor = datetime.combine(target_date, rule.start_time)
        limit_dt = datetime.combine(target_date, rule.end_time)
        while cursor + delta <= limit_dt:
            s_time = cursor.time()
            e_time = (cursor + delta).time()
            is_booked = any(
                a.start_time < e_time and a.end_time > s_time
                for a in active_appts
            )
            is_past = target_date == today and s_time <= current_time
            is_available = (not is_booked) and (not is_past)
            slots.append(
                SlotItem(
                    start_time=s_time.strftime("%H:%M"),
                    end_time=e_time.strftime("%H:%M"),
                    display=f"{s_time.strftime('%I:%M %p')} – {e_time.strftime('%I:%M %p')}",
                    is_booked=is_booked,
                    is_past=is_past,
                    is_available=is_available,
                )
            )
            cursor += delta

    return slots


def _generate_appointment_ref(db: Session) -> str:
    year = _opd_now().year
    for _ in range(50):
        cand = f"APT-{year}-{random.randint(1000, 9999)}"
        if not db.query(Appointment).filter(Appointment.appointment_ref == cand).first():
            return cand
    return f"APT-{year}-{random.randint(10000, 99999)}"


def _generate_daily_token(db: Session, target_date: date) -> str:
    existing_tokens = (
        db.query(Appointment.token_number)
        .filter(Appointment.date == target_date, Appointment.token_number.isnot(None))
        .all()
    )
    max_seq = 0
    used_tokens = set()
    for (tok,) in existing_tokens:
        if not tok:
            continue
        used_tokens.add(tok)
        m = re.search(r"(\d+)$", tok)
        if m:
            max_seq = max(max_seq, int(m.group(1)))

    next_seq = max(max_seq + 1, len(existing_tokens) + 1)
    while f"OPD-{next_seq:03d}" in used_tokens:
        next_seq += 1
    return f"OPD-{next_seq:03d}"


def book_appointment_slot(
    db: Session,
    patient: Patient,
    doctor_id: int,
    target_date: date,
    start_time_str: str,
    reason: str,
    booking_channel: str,
    booked_by_user: User,
    client_ip: str = "unknown",
) -> Appointment:
    # Step 1-5: Generate live slots & validate requested start time
    slots = generate_slots_for_doctor(db, doctor_id=doctor_id, target_date=target_date)
    matched = [s for s in slots if s.start_time == start_time_str]
    if not matched:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Requested start time '{start_time_str}' is not on this doctor's active schedule.",
        )

    slot = matched[0]
    if slot.is_past:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot book a slot whose start time has already passed.",
        )
    if slot.is_booked or not slot.is_available:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This time slot is already booked. Please pick another available slot.",
        )

    # Step 6: Prevent same patient double-booking same doctor on same date
    same_day_dup = (
        db.query(Appointment)
        .filter(
            Appointment.patient_id == patient.id,
            Appointment.doctor_id == doctor_id,
            Appointment.date == target_date,
            Appointment.status != AppointmentStatus.CANCELLED.value,
        )
        .first()
    )
    if same_day_dup:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Patient already has an active appointment with this doctor on the selected date.",
        )

    s_time = datetime.strptime(slot.start_time, "%H:%M").time()
    e_time = datetime.strptime(slot.end_time, "%H:%M").time()

    appt = Appointment(
        appointment_ref=_generate_appointment_ref(db),
        patient_id=patient.id,
        doctor_id=doctor_id,
        booked_by_user_id=booked_by_user.id,
        booking_channel=booking_channel,
        date=target_date,
        start_time=s_time,
        end_time=e_time,
        status=AppointmentStatus.CONFIRMED.value,
        intake_status=IntakeStatus.PENDING.value,
        token_number=_generate_daily_token(db, target_date),
        reason=(reason or "").strip(),
    )
    db.add(appt)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Selected slot was just reserved by another patient.",
        )
    db.refresh(appt)

    log_audit_event(
        db=db,
        event_type="appointment_booked",
        actor=booked_by_user.role,
        user_id=booked_by_user.id,
        patient_id=patient.id,
        ip_address=client_ip,
        description=f"Booked {appt.appointment_ref} ({booking_channel}) for {patient.patient_ref}",
        metadata={"appointment_id": appt.id, "channel": booking_channel},
    )
    return appt


def cancel_appointment(
    db: Session,
    appointment_id: int,
    acting_user: User,
    client_ip: str = "unknown",
) -> Appointment:
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found.")

    if acting_user.role == "patient":
        if not acting_user.patient_profile or appt.patient_id != acting_user.patient_profile.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot cancel another patient's appointment.")

    if appt.status in (AppointmentStatus.COMPLETED.value, AppointmentStatus.CANCELLED.value):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot cancel an appointment that is already {appt.status}.",
        )

    appt.status = AppointmentStatus.CANCELLED.value
    db.commit()
    db.refresh(appt)

    log_audit_event(
        db=db,
        event_type="appointment_cancelled",
        actor=acting_user.role,
        user_id=acting_user.id,
        patient_id=appt.patient_id,
        ip_address=client_ip,
        description=f"Cancelled appointment {appt.appointment_ref}",
        metadata={"appointment_id": appt.id},
    )
    return appt


def get_public_queue_board(db: Session, target_date: Optional[date] = None) -> List[QueueBoardItem]:
    """Privacy-safe anonymized OPD waiting-room token feed (no patient names or clinical notes)."""
    day = target_date or _opd_today()
    appts = (
        db.query(Appointment)
        .filter(
            Appointment.date == day,
            Appointment.status != AppointmentStatus.CANCELLED.value,
        )
        .order_by(Appointment.start_time.asc(), Appointment.id.asc())
        .all()
    )
    priority = {
        AppointmentStatus.IN_CONSULTATION.value: 0,
        AppointmentStatus.CONFIRMED.value: 1,
        AppointmentStatus.COMPLETED.value: 2,
    }
    appts.sort(key=lambda a: (priority.get(a.status, 3), a.start_time))
    return [
        QueueBoardItem(
            token_number=a.token_number or a.appointment_ref,
            date=a.date,
            slot_time=a.start_time.strftime("%H:%M"),
            doctor_name=a.doctor.user.full_name,
            specialty_name=a.doctor.specialty.name if a.doctor.specialty else None,
            room_number=a.doctor.room_number,
            status=a.status,
            intake_ready=(a.intake_status == IntakeStatus.SUMMARY_READY.value),
        )
        for a in appts
    ]
