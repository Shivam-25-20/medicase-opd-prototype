"""Kiosk endpoints: atomic visit-code redemption and staff-authenticated PIN unlock."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import CurrentActor, get_client_ip, require_staff_roles
from app.core.config import Settings, get_settings
from app.core.rate_limit import rate_limiter
from app.core.security import verify_secret
from app.db.base import utc_now
from app.db.session import get_db
from app.schemas.common import ApiResponse, MetaInfo
from app.schemas.reception import (
    KioskRedeemRequest,
    KioskRedeemResponse,
    KioskStaffUnlockRequest,
    KioskStaffUnlockResponse,
)
from app.services.audit import record_audit_event
from app.services.kiosk import redeem_visit_checkin_code_atomic, verify_optional_kiosk_headers


router = APIRouter(prefix="/kiosk", tags=["Kiosk"])


@router.post("/redeem", response_model=ApiResponse[KioskRedeemResponse])
def redeem_visit_code(
    payload: KioskRedeemRequest,
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[KioskRedeemResponse]:
    """Redeem a single-use visit code or opaque QR token to start patient intake."""
    client_ip = get_client_ip(request)
    device_code = request.headers.get("X-Kiosk-Code")
    device_token = request.headers.get("X-Kiosk-Token")

    rate_key = f"kiosk_redeem:{client_ip}:{device_code or 'web'}"
    decision = rate_limiter.check_sliding_window(rate_key, max_requests=10, window_seconds=60)
    if not decision.allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many check-in attempts. Please wait briefly before retrying.",
            headers={"Retry-After": str(decision.retry_after_seconds)},
        )

    result = redeem_visit_checkin_code_atomic(
        db,
        raw_visit_code=payload.visit_code,
        raw_qr_token=payload.qr_token,
        device_code=device_code,
        device_token=device_token,
        ip_address=client_ip,
        settings=settings,
    )
    return ApiResponse[KioskRedeemResponse](
        message="Check-in verified",
        data=result,
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post("/staff-unlock", response_model=ApiResponse[KioskStaffUnlockResponse])
def unlock_staff_kiosk_mode(
    payload: KioskStaffUnlockRequest,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("receptionist", "triage_nurse", "doctor", "admin")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[KioskStaffUnlockResponse]:
    """Verify both valid staff authentication AND Staff Lock PIN before unlocking kiosk controls."""
    assert actor.user is not None
    client_ip = get_client_ip(request)
    pin_rate_key = f"kiosk_staff_unlock:{actor.user.id}:{client_ip}"
    decision = rate_limiter.check_sliding_window(pin_rate_key, max_requests=5, window_seconds=60)
    if not decision.allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many staff PIN unlock attempts. Please wait briefly before retrying.",
            headers={"Retry-After": str(decision.retry_after_seconds)},
        )

    device_code = request.headers.get("X-Kiosk-Code")
    device_token = request.headers.get("X-Kiosk-Token")
    kiosk_device = verify_optional_kiosk_headers(
        db,
        device_code=device_code,
        device_token=device_token,
    )

    if not actor.user.staff_pin_hash or not verify_secret(payload.staff_pin, actor.user.staff_pin_hash):
        record_audit_event(
            db,
            event_type="kiosk_staff_unlock_failed",
            actor_user_id=actor.user.id,
            actor_role=actor.role,
            ip_address=client_ip,
            outcome="denied",
            details={"kiosk_device_id": kiosk_device.id if kiosk_device else None},
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid staff lock PIN.",
        )

    record_audit_event(
        db,
        event_type="kiosk_staff_unlock",
        actor_user_id=actor.user.id,
        actor_role=actor.role,
        target_type="kiosk_device" if kiosk_device else None,
        target_id=str(kiosk_device.id) if kiosk_device else None,
        ip_address=client_ip,
        outcome="success",
    )
    db.commit()

    return ApiResponse[KioskStaffUnlockResponse](
        message="Staff kiosk mode unlocked",
        data=KioskStaffUnlockResponse(
            unlocked=True,
            staff_username=actor.user.username,
            staff_role=actor.role,
            auto_lock_seconds=settings.KIOSK_INACTIVITY_TIMEOUT_SECONDS,
            warning_seconds=settings.KIOSK_WARNING_SECONDS,
        ),
        meta=MetaInfo(timestamp=utc_now()),
    )
