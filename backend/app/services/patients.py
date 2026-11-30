"""Patient registration, UHID generation, and multi-rule duplicate detection."""

from datetime import date, datetime, timezone
import secrets

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.db.seed import normalize_phone, normalize_text
from app.models.patient import Patient
from app.schemas.patients import (
    DuplicateCandidateOut,
    DuplicateCheckRequest,
    DuplicateCheckResult,
    PatientOut,
)


def normalize_uhid(uhid: str) -> str:
    """Normalize UHID string for case-insensitive exact comparison."""
    return uhid.strip().upper()


def generate_synthetic_uhid(db: Session) -> str:
    """Generate a unique synthetic UHID such as MC-SYN-2026-00005."""
    year = datetime.now(timezone.utc).year
    prefix = f"MC-SYN-{year}-"
    existing_count = db.scalar(select(func.count(Patient.id))) or 0
    seq_num = existing_count + 1
    while True:
        candidate = f"{prefix}{seq_num:04d}"
        if db.scalar(select(Patient.id).where(Patient.uhid == candidate)) is None:
            return candidate
        seq_num += 1
        if seq_num > existing_count + 1000:
            candidate = f"{prefix}{secrets.token_hex(3).upper()}"
            if db.scalar(select(Patient.id).where(Patient.uhid == candidate)) is None:
                return candidate


def calculate_age_years(dob: date | None, explicit_age: int | None) -> int | None:
    """Compute age in years from date_of_birth if not explicitly given."""
    if explicit_age is not None:
        return explicit_age
    if dob is None:
        return None
    today = date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


def find_duplicate_candidates(db: Session, payload: DuplicateCheckRequest) -> DuplicateCheckResult:
    """
    Search for potential duplicate patients without automatically merging records.

    Matching rules:
    1. Exact normalized UHID (if provided) -> exact_uhid.
    2. Verified/normalized phone + matching date_of_birth -> strong_match.
    3. Normalized name + matching date_of_birth + another matching demographic field -> strong_match.
    4. Name alone, phone alone, or name + DOB without extra field -> possible_match (manual review).
    """
    norm_uhid = normalize_uhid(payload.uhid) if payload.uhid else None
    norm_name = normalize_text(payload.full_name)
    norm_phone = normalize_phone(payload.phone)
    norm_ec_phone = normalize_phone(payload.emergency_contact_phone)

    filters = [Patient.normalized_name == norm_name]
    if norm_uhid:
        filters.append(Patient.uhid == norm_uhid)
    if norm_phone:
        filters.append(Patient.normalized_phone == norm_phone)

    rows = db.scalars(select(Patient).where(or_(*filters)).limit(50)).all()
    candidates: list[DuplicateCandidateOut] = []

    for patient in rows:
        matched_fields: list[str] = []
        uhid_match = bool(norm_uhid and patient.uhid == norm_uhid)
        name_match = patient.normalized_name == norm_name
        dob_match = bool(payload.date_of_birth and patient.date_of_birth and patient.date_of_birth == payload.date_of_birth)
        phone_match = bool(norm_phone and patient.normalized_phone and patient.normalized_phone == norm_phone)
        sex_match = bool(
            payload.sex != "unspecified" and patient.sex != "unspecified" and patient.sex == payload.sex
        )
        age_match = bool(
            payload.age_years is not None and patient.age_years is not None and patient.age_years == payload.age_years
        )
        ec_phone_match = bool(
            norm_ec_phone
            and patient.emergency_contact_phone
            and normalize_phone(patient.emergency_contact_phone) == norm_ec_phone
        )

        if uhid_match:
            matched_fields.append("uhid")
        if name_match:
            matched_fields.append("full_name")
        if dob_match:
            matched_fields.append("date_of_birth")
        if phone_match:
            matched_fields.append("phone")
        if sex_match:
            matched_fields.append("sex")
        if age_match:
            matched_fields.append("age_years")
        if ec_phone_match:
            matched_fields.append("emergency_contact_phone")

        if uhid_match:
            level = "exact_uhid"
        elif (phone_match and dob_match) or (name_match and dob_match and (sex_match or phone_match or ec_phone_match)):
            level = "strong_match"
        elif name_match or phone_match:
            # A matching name or phone alone is never sufficient to confirm identity.
            level = "possible_match"
        else:
            continue

        candidates.append(
            DuplicateCandidateOut(
                patient=PatientOut.model_validate(patient),
                match_level=level,
                matched_fields=matched_fields,
                requires_manual_review=True,
            )
        )

    priority = {"exact_uhid": 0, "strong_match": 1, "possible_match": 2}
    candidates.sort(key=lambda c: priority[c.match_level])

    has_exact = any(c.match_level == "exact_uhid" for c in candidates)
    has_strong = any(c.match_level == "strong_match" for c in candidates)
    has_possible = any(c.match_level == "possible_match" for c in candidates)

    if has_exact:
        guidance = "Exact UHID match found. Select the existing patient instead of registering a duplicate UHID."
    elif has_strong or has_possible:
        guidance = (
            "Potential duplicate records found. Review manually; name or phone alone never confirms identity "
            "and records are never merged automatically."
        )
    else:
        guidance = "No matching records found."

    return DuplicateCheckResult(
        has_exact_uhid=has_exact,
        has_strong_matches=has_strong,
        has_possible_matches=has_possible,
        candidates=candidates,
        guidance=guidance,
    )
