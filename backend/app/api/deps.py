"""FastAPI dependencies for authentication, RBAC enforcement, CSRF checks, and kiosk tokens."""

from dataclasses import dataclass
from datetime import datetime, timezone
import hmac
from typing import Callable, Literal

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import Settings, get_settings
from app.core.security import decode_jwt_token
from app.db.session import get_db
from app.models.auth import User, UserSession


ACCESS_COOKIE_NAME = "medicase_access_token"
REFRESH_COOKIE_NAME = "medicase_refresh_token"
STATE_CHANGING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


@dataclass(frozen=True)
class CurrentActor:
    """Authenticated principal resolved from JWT access token or encounter-scoped kiosk token."""

    user: User | None
    role: str
    session_id: int | None = None
    encounter_id: int | None = None
    patient_id: int | None = None
    kiosk_device_id: int | None = None
    auth_via: Literal["bearer", "cookie", "patient_kiosk"] = "bearer"


def get_client_ip(request: Request) -> str:
    """Extract client IP address safely."""
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def validate_csrf_double_submit(request: Request, settings: Settings) -> None:
    """Require matching X-CSRF-Token header and CSRF cookie on cookie-authenticated mutations."""
    cookie_csrf = request.cookies.get(settings.CSRF_COOKIE_NAME)
    header_csrf = request.headers.get("X-CSRF-Token")
    if not cookie_csrf or not header_csrf or not hmac.compare_digest(cookie_csrf, header_csrf):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF validation failed.",
        )


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def get_current_actor(
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> CurrentActor:
    """Resolve and validate the authenticated user or patient kiosk token."""
    auth_header = request.headers.get("Authorization", "")
    raw_token: str | None = None
    auth_via: Literal["bearer", "cookie", "patient_kiosk"] = "bearer"

    if auth_header.startswith("Bearer "):
        raw_token = auth_header[7:].strip()
        auth_via = "bearer"
    elif ACCESS_COOKIE_NAME in request.cookies:
        raw_token = request.cookies.get(ACCESS_COOKIE_NAME)
        auth_via = "cookie"

    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )

    if auth_via == "cookie" and request.method.upper() in STATE_CHANGING_METHODS:
        validate_csrf_double_submit(request, settings)

    payload = decode_jwt_token(raw_token, settings.SECRET_KEY)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired credentials.",
        )

    token_type = payload.get("type")
    if token_type == "patient_kiosk":
        encounter_id = payload.get("encounter_id")
        patient_id = payload.get("patient_id")
        if not isinstance(encounter_id, int) or not isinstance(patient_id, int):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid kiosk session.")
        return CurrentActor(
            user=None,
            role="patient",
            encounter_id=encounter_id,
            patient_id=patient_id,
            kiosk_device_id=payload.get("kiosk_device_id"),
            auth_via="patient_kiosk",
        )

    if token_type != "access":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type.")

    try:
        user_id = int(payload["sub"])
        session_id = int(payload["sid"])
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Malformed credentials.") from exc

    user = db.scalar(
        select(User).options(joinedload(User.role)).where(User.id == user_id, User.is_active.is_(True))
    )
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account is inactive or unavailable.")

    session_row = db.scalar(
        select(UserSession).where(
            UserSession.id == session_id,
            UserSession.user_id == user.id,
        )
    )
    now = datetime.now(timezone.utc)
    if session_row is None or session_row.revoked_at is not None or _as_utc(session_row.expires_at) <= now:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session has expired or been revoked.")

    return CurrentActor(
        user=user,
        role=user.role.name,
        session_id=session_row.id,
        auth_via=auth_via,
    )


def require_roles(*allowed_roles: str) -> Callable[[CurrentActor], CurrentActor]:
    """Dependency factory enforcing backend role-based access control."""

    def _checker(actor: CurrentActor = Depends(get_current_actor)) -> CurrentActor:
        if actor.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient role permissions for this action.",
            )
        return actor

    return _checker


def require_staff_roles(*allowed_roles: str) -> Callable[[CurrentActor], CurrentActor]:
    """Dependency factory requiring an authenticated staff User account in allowed roles."""

    def _checker(actor: CurrentActor = Depends(get_current_actor)) -> CurrentActor:
        if actor.user is None or actor.role == "patient" or actor.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Staff authorization required.",
            )
        return actor

    return _checker
