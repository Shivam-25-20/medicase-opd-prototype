"""Authentication endpoints: login, refresh rotation, logout, and current actor."""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import (
    ACCESS_COOKIE_NAME,
    CurrentActor,
    REFRESH_COOKIE_NAME,
    get_client_ip,
    get_current_actor,
    validate_csrf_double_submit,
)
from app.core.config import Settings, get_settings
from app.core.rate_limit import rate_limiter
from app.core.security import (
    create_access_token,
    generate_opaque_token,
    hash_token_sha256,
    verify_secret,
)
from app.db.base import utc_now
from app.db.session import get_db
from app.models.auth import User, UserSession
from app.schemas.auth import AuthUserOut, DoctorProfileSummary, LoginRequest, LoginResponseData
from app.schemas.common import ApiResponse, MetaInfo
from app.services.audit import record_audit_event


router = APIRouter(prefix="/auth", tags=["Authentication"])


def _serialize_user(user: User) -> AuthUserOut:
    doc_summary = (
        DoctorProfileSummary.model_validate(user.doctor_profile) if user.doctor_profile is not None else None
    )
    return AuthUserOut(
        id=user.id,
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        role=user.role.name,
        is_active=user.is_active,
        last_login_at=user.last_login_at,
        doctor_profile=doc_summary,
    )


def _set_auth_cookies(
    response: Response,
    *,
    access_token: str,
    refresh_token: str,
    csrf_token: str,
    settings: Settings,
) -> None:
    response.set_cookie(
        key=ACCESS_COOKIE_NAME,
        value=access_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600,
        path=f"{settings.API_V1_PREFIX}/auth",
    )
    response.set_cookie(
        key=settings.CSRF_COOKIE_NAME,
        value=csrf_token,
        httponly=False,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600,
        path="/",
    )


def _clear_auth_cookies(response: Response, settings: Settings) -> None:
    response.delete_cookie(key=ACCESS_COOKIE_NAME, path="/")
    response.delete_cookie(key=REFRESH_COOKIE_NAME, path=f"{settings.API_V1_PREFIX}/auth")
    response.delete_cookie(key=settings.CSRF_COOKIE_NAME, path="/")


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


@router.post("/login", response_model=ApiResponse[LoginResponseData])
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[LoginResponseData]:
    """Authenticate a staff user and issue HttpOnly session cookies + short-lived access JWT."""
    client_ip = get_client_ip(request)
    normalized_id = payload.identifier.strip().lower()

    decision = rate_limiter.check_login_allowed(client_ip, normalized_id)
    if not decision.allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many failed sign-in attempts. Please wait before trying again.",
            headers={"Retry-After": str(decision.retry_after_seconds)},
        )

    user = db.scalar(
        select(User)
        .options(joinedload(User.role), joinedload(User.doctor_profile))
        .where(
            or_(
                User.username == normalized_id,
                User.email == normalized_id,
            )
        )
    )

    if user is None or not user.is_active or not verify_secret(payload.password, user.password_hash):
        rate_limiter.record_login_failure(client_ip, normalized_id)
        record_audit_event(
            db,
            event_type="auth_login_failed",
            actor_user_id=user.id if user else None,
            actor_role=user.role.name if user else None,
            ip_address=client_ip,
            outcome="failure",
            details={"identifier": normalized_id},
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password.",
        )

    rate_limiter.record_login_success(client_ip, normalized_id)
    now = utc_now()
    user.last_login_at = now

    raw_refresh = generate_opaque_token(32)
    refresh_hash = hash_token_sha256(raw_refresh, pepper=settings.SECRET_KEY)
    session_row = UserSession(
        user_id=user.id,
        refresh_token_hash=refresh_hash,
        user_agent=(request.headers.get("User-Agent") or "")[:255] or None,
        ip_address=client_ip,
        created_at=now,
        expires_at=now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        last_used_at=now,
    )
    db.add(session_row)
    db.flush()

    access_token = create_access_token(
        user_id=user.id,
        role=user.role.name,
        session_id=session_row.id,
        secret_key=settings.SECRET_KEY,
        expires_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
    )
    csrf_token = generate_opaque_token(24)

    record_audit_event(
        db,
        event_type="auth_login_success",
        actor_user_id=user.id,
        actor_role=user.role.name,
        target_type="user_session",
        target_id=str(session_row.id),
        ip_address=client_ip,
        outcome="success",
    )
    db.commit()

    _set_auth_cookies(
        response,
        access_token=access_token,
        refresh_token=raw_refresh,
        csrf_token=csrf_token,
        settings=settings,
    )

    return ApiResponse[LoginResponseData](
        message="Signed in successfully",
        data=LoginResponseData(
            access_token=access_token,
            csrf_token=csrf_token,
            expires_in_seconds=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=_serialize_user(user),
        ),
        meta=MetaInfo(timestamp=now),
    )


@router.post("/refresh", response_model=ApiResponse[LoginResponseData])
def refresh_session(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[LoginResponseData]:
    """Rotate refresh token and issue fresh access + CSRF tokens with reuse detection."""
    validate_csrf_double_submit(request, settings)
    raw_refresh = request.cookies.get(REFRESH_COOKIE_NAME)
    if not raw_refresh:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh cookie missing.")

    client_ip = get_client_ip(request)
    refresh_hash = hash_token_sha256(raw_refresh, pepper=settings.SECRET_KEY)
    session_row = db.scalar(select(UserSession).where(UserSession.refresh_token_hash == refresh_hash))

    if session_row is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token.")

    now = utc_now()
    if session_row.revoked_at is not None:
        # Previously rotated or revoked refresh token replayed: revoke all active sessions for user.
        active_sessions = db.scalars(
            select(UserSession).where(
                UserSession.user_id == session_row.user_id,
                UserSession.revoked_at.is_(None),
            )
        ).all()
        for active in active_sessions:
            active.revoked_at = now
        record_audit_event(
            db,
            event_type="refresh_token_reuse_detected",
            actor_user_id=session_row.user_id,
            target_type="user_session",
            target_id=str(session_row.id),
            ip_address=client_ip,
            outcome="denied",
            details={"revoked_sessions_count": len(active_sessions)},
        )
        db.commit()
        _clear_auth_cookies(response, settings)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session invalidated due to token reuse. Please sign in again.",
        )

    if _as_utc(session_row.expires_at) <= now:
        session_row.revoked_at = now
        db.commit()
        _clear_auth_cookies(response, settings)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token expired.")

    user = db.scalar(
        select(User)
        .options(joinedload(User.role), joinedload(User.doctor_profile))
        .where(User.id == session_row.user_id, User.is_active.is_(True))
    )
    if user is None:
        session_row.revoked_at = now
        db.commit()
        _clear_auth_cookies(response, settings)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account is unavailable.")

    # Rotate by revoking the used session row and creating a replacement session row.
    session_row.revoked_at = now
    session_row.last_used_at = now

    new_raw_refresh = generate_opaque_token(32)
    new_session = UserSession(
        user_id=user.id,
        refresh_token_hash=hash_token_sha256(new_raw_refresh, pepper=settings.SECRET_KEY),
        user_agent=(request.headers.get("User-Agent") or "")[:255] or None,
        ip_address=client_ip,
        created_at=now,
        expires_at=now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        last_used_at=now,
    )
    db.add(new_session)
    db.flush()

    new_access = create_access_token(
        user_id=user.id,
        role=user.role.name,
        session_id=new_session.id,
        secret_key=settings.SECRET_KEY,
        expires_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
    )
    new_csrf = generate_opaque_token(24)
    db.commit()

    _set_auth_cookies(
        response,
        access_token=new_access,
        refresh_token=new_raw_refresh,
        csrf_token=new_csrf,
        settings=settings,
    )

    return ApiResponse[LoginResponseData](
        message="Session refreshed",
        data=LoginResponseData(
            access_token=new_access,
            csrf_token=new_csrf,
            expires_in_seconds=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=_serialize_user(user),
        ),
        meta=MetaInfo(timestamp=now),
    )


@router.post("/logout", response_model=ApiResponse[dict[str, bool]])
def logout(
    request: Request,
    response: Response,
    actor: CurrentActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[dict[str, bool]]:
    """Revoke the active staff session and clear auth cookies."""
    now = utc_now()
    if actor.session_id is not None:
        session_row = db.get(UserSession, actor.session_id)
        if session_row is not None and session_row.revoked_at is None:
            session_row.revoked_at = now
            record_audit_event(
                db,
                event_type="session_revoked",
                actor_user_id=actor.user.id if actor.user else None,
                actor_role=actor.role,
                target_type="user_session",
                target_id=str(session_row.id),
                ip_address=get_client_ip(request),
                outcome="success",
            )
            db.commit()

    _clear_auth_cookies(response, settings)
    return ApiResponse[dict[str, bool]](
        message="Signed out",
        data={"logged_out": True},
        meta=MetaInfo(timestamp=now),
    )


@router.post("/revoke-all-sessions", response_model=ApiResponse[dict[str, int]])
def revoke_all_own_sessions(
    request: Request,
    response: Response,
    actor: CurrentActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[dict[str, int]]:
    """Revoke every active session belonging to the current authenticated staff user."""
    if actor.user is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Staff authentication required.")

    now = utc_now()
    active_sessions = db.scalars(
        select(UserSession).where(
            UserSession.user_id == actor.user.id,
            UserSession.revoked_at.is_(None),
        )
    ).all()
    for sess in active_sessions:
        sess.revoked_at = now

    record_audit_event(
        db,
        event_type="session_revoked_all",
        actor_user_id=actor.user.id,
        actor_role=actor.role,
        target_type="user",
        target_id=str(actor.user.id),
        ip_address=get_client_ip(request),
        details={"revoked_count": len(active_sessions)},
    )
    db.commit()
    _clear_auth_cookies(response, settings)
    return ApiResponse[dict[str, int]](
        message="All sessions revoked",
        data={"revoked_count": len(active_sessions)},
        meta=MetaInfo(timestamp=now),
    )


@router.get("/me", response_model=ApiResponse[AuthUserOut])
def get_me(
    actor: CurrentActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
) -> ApiResponse[AuthUserOut]:
    """Return current authenticated staff user profile."""
    if actor.user is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Staff account required.")
    user = db.scalar(
        select(User)
        .options(joinedload(User.role), joinedload(User.doctor_profile))
        .where(User.id == actor.user.id)
    )
    assert user is not None
    return ApiResponse[AuthUserOut](
        message="Authenticated user profile",
        data=_serialize_user(user),
        meta=MetaInfo(timestamp=utc_now()),
    )
