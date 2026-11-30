"""Kiosk check-in code issuance, revocation, atomic redemption, and staff unlock logic."""

from datetime import timedelta

from fastapi import HTTPException, status
from sqlalchemy import select, text, update
from sqlalchemy.orm import Session, joinedload

from app.core.config import Settings
from app.core.security import (
    create_patient_kiosk_token,
    generate_opaque_token,
    generate_visit_code,
    hash_token_sha256,
    normalize_visit_code,
    verify_secret,
)
from app.db.base import utc_now
from app.models.hospital import Department
from app.models.kiosk import KioskDevice, VisitCheckinCode
from app.models.patient import Encounter, EncounterStatusHistory
from app.schemas.reception import KioskRedeemResponse, VisitCodeOut
from app.services.audit import record_audit_event


NON_REDEEMABLE_ENCOUNTER_STATUSES = {"completed", "no_show", "cancelled"}


def issue_visit_checkin_code(
    db: Session,
    *,
    encounter: Encounter,
    actor_user_id: int | None,
    actor_role: str,
    ip_address: str,
    settings: Settings,
) -> VisitCodeOut:
    """Revoke prior unredeemed codes for an encounter and issue a new single-use code + QR token."""
    if encounter.status in NON_REDEEMABLE_ENCOUNTER_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot issue check-in code for a closed or cancelled encounter.",
        )

    now = utc_now()
    # Revoke any previously active unredeemed check-in codes for this encounter.
    existing_active = db.scalars(
        select(VisitCheckinCode).where(
            VisitCheckinCode.encounter_id == encounter.id,
            VisitCheckinCode.redeemed_at.is_(None),
            VisitCheckinCode.revoked_at.is_(None),
        )
    ).all()
    for prev in existing_active:
        prev.revoked_at = now
        prev.revoked_by_user_id = actor_user_id

    raw_code = generate_visit_code()
    raw_qr_token = generate_opaque_token(32)
    expires_at = now + timedelta(minutes=settings.VISIT_CODE_TTL_MINUTES)

    code_row = VisitCheckinCode(
        encounter_id=encounter.id,
        code_hash=hash_token_sha256(normalize_visit_code(raw_code), pepper=settings.SECRET_KEY),
        qr_token_hash=hash_token_sha256(raw_qr_token, pepper=settings.SECRET_KEY),
        expires_at=expires_at,
        issued_by_user_id=actor_user_id,
        created_at=now,
    )
    db.add(code_row)
    db.flush()

    record_audit_event(
        db,
        event_type="visit_code_issued",
        actor_user_id=actor_user_id,
        actor_role=actor_role,
        target_type="visit_checkin_code",
        target_id=str(code_row.id),
        encounter_id=encounter.id,
        ip_address=ip_address,
        details={"expires_at": expires_at.isoformat()},
    )

    return VisitCodeOut(
        visit_code_id=code_row.id,
        encounter_id=encounter.id,
        visit_code=raw_code,
        qr_token=raw_qr_token,
        expires_at=expires_at,
        token_display=encounter.token_display,
    )


def revoke_visit_checkin_code(
    db: Session,
    *,
    visit_code_id: int,
    actor_user_id: int | None,
    actor_role: str,
    ip_address: str,
) -> VisitCheckinCode:
    """Revoke an active visit check-in code so it can no longer be redeemed."""
    code_row = db.get(VisitCheckinCode, visit_code_id)
    if code_row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Visit check-in code not found.")
    if code_row.redeemed_at is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Code has already been redeemed.")

    now = utc_now()
    if code_row.revoked_at is None:
        code_row.revoked_at = now
        code_row.revoked_by_user_id = actor_user_id
        record_audit_event(
            db,
            event_type="visit_code_revoked",
            actor_user_id=actor_user_id,
            actor_role=actor_role,
            target_type="visit_checkin_code",
            target_id=str(code_row.id),
            encounter_id=code_row.encounter_id,
            ip_address=ip_address,
        )
        db.commit()
    return code_row


def verify_optional_kiosk_headers(
    db: Session,
    *,
    device_code: str | None,
    device_token: str | None,
) -> KioskDevice | None:
    """Validate kiosk device credentials when headers are supplied."""
    if not device_code and not device_token:
        return None
    if not device_code or not device_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid kiosk device credentials.")

    kiosk = db.scalar(select(KioskDevice).where(KioskDevice.device_code == device_code.strip().upper()))
    if (
        kiosk is None
        or not kiosk.is_active
        or kiosk.revoked_at is not None
        or not verify_secret(device_token, kiosk.device_token_hash)
    ):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Kiosk device is invalid or revoked.")

    kiosk.last_seen_at = utc_now()
    return kiosk


def redeem_visit_checkin_code_atomic(
    db: Session,
    *,
    raw_visit_code: str | None,
    raw_qr_token: str | None,
    device_code: str | None,
    device_token: str | None,
    ip_address: str,
    settings: Settings,
) -> KioskRedeemResponse:
    """Atomically redeem a single-use visit code or QR token without disclosing patient existence."""
    generic_error = HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Invalid, expired, or already used check-in code.",
    )

    dialect_name = db.bind.dialect.name if db.bind is not None else "sqlite"
    if dialect_name == "sqlite":
        if db.in_transaction() and not db.new and not db.dirty and not db.deleted:
            db.rollback()
        if not db.in_transaction():
            db.execute(text("BEGIN IMMEDIATE"))

    kiosk_device = verify_optional_kiosk_headers(
        db,
        device_code=device_code,
        device_token=device_token,
    )

    code_row: VisitCheckinCode | None = None
    if raw_qr_token:
        qr_hash = hash_token_sha256(raw_qr_token.strip(), pepper=settings.SECRET_KEY)
        code_row = db.scalar(select(VisitCheckinCode).where(VisitCheckinCode.qr_token_hash == qr_hash))
    elif raw_visit_code:
        norm = normalize_visit_code(raw_visit_code)
        code_hash = hash_token_sha256(norm, pepper=settings.SECRET_KEY)
        code_row = db.scalar(select(VisitCheckinCode).where(VisitCheckinCode.code_hash == code_hash))

    if code_row is None:
        record_audit_event(
            db,
            event_type="visit_code_redeem_failed",
            ip_address=ip_address,
            outcome="failure",
            details={"reason": "unrecognized_or_invalid"},
        )
        db.commit()
        raise generic_error

    now = utc_now()
    # Atomic single-use update prevents simultaneous double-redemption across concurrent requests.
    res = db.execute(
        update(VisitCheckinCode)
        .where(
            VisitCheckinCode.id == code_row.id,
            VisitCheckinCode.redeemed_at.is_(None),
            VisitCheckinCode.revoked_at.is_(None),
            VisitCheckinCode.expires_at > now,
        )
        .values(
            redeemed_at=now,
            redeemed_by_kiosk_id=kiosk_device.id if kiosk_device else None,
        )
        .execution_options(synchronize_session=False)
    )
    if res.rowcount != 1:
        record_audit_event(
            db,
            event_type="visit_code_redeem_failed",
            target_type="visit_checkin_code",
            target_id=str(code_row.id),
            encounter_id=code_row.encounter_id,
            ip_address=ip_address,
            outcome="denied",
            details={"reason": "expired_revoked_or_already_used"},
        )
        db.commit()
        raise generic_error

    encounter = db.scalar(
        select(Encounter)
        .options(joinedload(Encounter.department))
        .where(Encounter.id == code_row.encounter_id)
    )
    if encounter is None or encounter.status in NON_REDEEMABLE_ENCOUNTER_STATUSES:
        db.rollback()
        raise generic_error

    prev_status = encounter.status
    if encounter.status == "registered":
        encounter.status = "kiosk_in_progress"
    if encounter.intake_started_at is None:
        encounter.intake_started_at = now

    if prev_status != encounter.status:
        db.add(
            EncounterStatusHistory(
                encounter_id=encounter.id,
                from_status=prev_status,
                to_status=encounter.status,
                to_department_id=encounter.department_id,
                action="kiosk_visit_code_redeemed",
                notes="Patient started kiosk check-in via single-use code.",
                created_at=now,
            )
        )

    record_audit_event(
        db,
        event_type="visit_code_redeemed",
        actor_role="patient",
        target_type="visit_checkin_code",
        target_id=str(code_row.id),
        encounter_id=encounter.id,
        ip_address=ip_address,
        outcome="success",
        details={"kiosk_device_id": kiosk_device.id if kiosk_device else None},
    )
    db.commit()

    dept: Department = encounter.department
    patient_token = create_patient_kiosk_token(
        encounter_id=encounter.id,
        patient_id=encounter.patient_id,
        kiosk_device_id=kiosk_device.id if kiosk_device else None,
        secret_key=settings.SECRET_KEY,
    )
    return KioskRedeemResponse(
        patient_token=patient_token,
        encounter_id=encounter.id,
        encounter_code=encounter.encounter_code,
        token_display=encounter.token_display,
        department_code=dept.code,
        department_name=dept.name,
        department_name_hi=dept.name_hi,
        selected_language=encounter.selected_language,
        kiosk_inactivity_timeout_seconds=settings.KIOSK_INACTIVITY_TIMEOUT_SECONDS,
        kiosk_warning_seconds=settings.KIOSK_WARNING_SECONDS,
    )
