"""Public read-only waiting-room queue display endpoint (strictly zero patient PII)."""

from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.db.base import utc_now
from app.db.session import get_db
from app.models.hospital import AppSetting, DoctorProfile
from app.models.patient import Encounter
from app.schemas.common import ApiResponse, MetaInfo
from app.schemas.phase8 import PublicQueueDisplayOut, PublicQueueEntryOut


router = APIRouter(prefix="/public", tags=["Public Queue Display"])

WAITING_DISPLAY_STATUSES = (
    "registered",
    "kiosk_in_progress",
    "intake_completed",
    "triage_completed",
    "waiting_doctor",
)
CALLED_DISPLAY_STATUSES = ("called", "in_consultation")


@router.get("/queue-display", response_model=ApiResponse[PublicQueueDisplayOut])
def get_public_queue_display(
    service_date: date | None = None,
    department_code: str | None = None,
    db: Session = Depends(get_db),
) -> ApiResponse[PublicQueueDisplayOut]:
    """Return minimal public OPD waiting-room display without patient names, UHID, or IDs."""
    cfg_setting = db.scalar(select(AppSetting).where(AppSetting.key == "public_queue_config"))
    cfg = cfg_setting.value_json if cfg_setting and isinstance(cfg_setting.value_json, dict) else {}
    refresh_seconds = int(cfg.get("refresh_seconds", 15))
    show_doctor = bool(cfg.get("show_doctor_name", True))
    show_room = bool(cfg.get("show_room_number", True))

    target_date = service_date or date.today()
    stmt = (
        select(Encounter)
        .options(
            joinedload(Encounter.department),
            joinedload(Encounter.doctor).joinedload(DoctorProfile.user),
        )
        .where(
            Encounter.service_date == target_date,
            Encounter.status.in_(WAITING_DISPLAY_STATUSES + CALLED_DISPLAY_STATUSES),
        )
        .order_by(Encounter.is_escalated.desc(), Encounter.created_at.asc(), Encounter.token_number.asc())
    )
    encounters = db.scalars(stmt).all()

    entries: list[PublicQueueEntryOut] = []
    for enc in encounters:
        if department_code and enc.department.code != department_code.upper():
            continue
        display_status = "Called" if enc.status in CALLED_DISPLAY_STATUSES else "Waiting"
        room = (
            enc.doctor.consultation_room
            if enc.doctor and enc.doctor.consultation_room
            else enc.department.room_number
        )
        entries.append(
            PublicQueueEntryOut(
                department_code=enc.department.code,
                department_name=enc.department.name,
                department_name_hi=enc.department.name_hi,
                token_display=enc.token_display,
                doctor_name=(enc.doctor.user.full_name if show_doctor and enc.doctor and enc.doctor.user else None),
                room_number=(room if show_room else None),
                display_status=display_status,
            )
        )

    now = utc_now()
    return ApiResponse[PublicQueueDisplayOut](
        message="Public queue display retrieved",
        data=PublicQueueDisplayOut(
            refresh_seconds=refresh_seconds,
            last_updated_at=now,
            entries=entries,
        ),
        meta=MetaInfo(timestamp=now),
    )
