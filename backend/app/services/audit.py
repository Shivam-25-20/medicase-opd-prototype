"""Audit logging service that strips secrets and raw tokens before persistence."""

from typing import Any

from sqlalchemy.orm import Session

from app.models.auth import AuditEvent


REDACTED_KEYS = {
    "password",
    "password_hash",
    "secret",
    "secret_key",
    "token",
    "access_token",
    "refresh_token",
    "refresh_token_hash",
    "visit_code",
    "qr_token",
    "device_token",
    "staff_pin",
    "api_key",
    "gemini_api_key",
}


def sanitize_audit_details(value: Any) -> Any:
    """Recursively redact sensitive fields from audit metadata."""
    if isinstance(value, dict):
        cleaned: dict[str, Any] = {}
        for k, v in value.items():
            if str(k).lower() in REDACTED_KEYS:
                cleaned[str(k)] = "[REDACTED]"
            else:
                cleaned[str(k)] = sanitize_audit_details(v)
        return cleaned
    if isinstance(value, list):
        return [sanitize_audit_details(item) for item in value]
    return value


def record_audit_event(
    db: Session,
    *,
    event_type: str,
    actor_user_id: int | None = None,
    actor_role: str | None = None,
    target_type: str | None = None,
    target_id: str | None = None,
    encounter_id: int | None = None,
    ip_address: str | None = None,
    outcome: str = "success",
    details: dict[str, Any] | None = None,
) -> AuditEvent:
    """Append a sanitized audit event into the current database transaction."""
    event = AuditEvent(
        event_type=event_type,
        actor_user_id=actor_user_id,
        actor_role=actor_role,
        target_type=target_type,
        target_id=target_id,
        encounter_id=encounter_id,
        ip_address=ip_address,
        outcome=outcome,
        details_json=sanitize_audit_details(details) if details is not None else None,
    )
    db.add(event)
    db.flush()
    return event
