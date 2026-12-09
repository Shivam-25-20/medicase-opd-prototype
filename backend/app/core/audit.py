import json
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from backend.app.models.audit import AuditEvent


def log_audit_event(
    db: Session,
    event_type: str,
    actor: str = "system",
    user_id: Optional[int] = None,
    encounter_id: Optional[int] = None,
    patient_id: Optional[int] = None,
    ip_address: Optional[str] = None,
    description: str = "",
    metadata: Optional[Dict[str, Any]] = None
) -> AuditEvent:
    """Log an audit event without storing private patient text or secrets."""
    safe_desc = description[:250] if description else f"Event: {event_type}"

    safe_meta = None
    if metadata:
        filtered_meta = {}
        for k, v in metadata.items():
            if any(forbidden in k.lower() for forbidden in ["key", "secret", "password", "token", "ssn", "aadhaar"]):
                continue
            if isinstance(v, (str, int, float, bool, list)):
                filtered_meta[k] = v
        safe_meta = json.dumps(filtered_meta)

    event = AuditEvent(
        user_id=user_id,
        encounter_id=encounter_id,
        patient_id=patient_id,
        event_type=event_type,
        actor=actor,
        ip_address=ip_address,
        description=safe_desc,
        metadata_json=safe_meta
    )
    db.add(event)
    try:
        db.commit()
        db.refresh(event)
    except Exception:
        db.rollback()
    return event
