"""Reception-controlled patient search, duplicate check, and registration routes."""

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.api.deps import CurrentActor, get_client_ip, require_staff_roles
from app.db.base import utc_now
from app.db.seed import normalize_phone, normalize_text
from app.db.session import get_db
from app.models.patient import Patient
from app.schemas.common import ApiResponse, MetaInfo
from app.schemas.patients import (
    DuplicateCheckRequest,
    DuplicateCheckResult,
    PatientCreateRequest,
    PatientOut,
    PatientUpdateRequest,
)
from app.services.audit import record_audit_event
from app.services.patients import (
    calculate_age_years,
    find_duplicate_candidates,
    generate_synthetic_uhid,
    normalize_uhid,
)


router = APIRouter(prefix="/patients", tags=["Patients"])


@router.post("/duplicate-check", response_model=ApiResponse[DuplicateCheckResult])
def check_patient_duplicates(
    payload: DuplicateCheckRequest,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("receptionist", "admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[DuplicateCheckResult]:
    """Check for potential duplicate patient records before registration."""
    result = find_duplicate_candidates(db, payload)
    if result.candidates:
        record_audit_event(
            db,
            event_type="patient_duplicate_check",
            actor_user_id=actor.user.id if actor.user else None,
            actor_role=actor.role,
            ip_address=get_client_ip(request),
            details={
                "candidate_count": len(result.candidates),
                "has_exact_uhid": result.has_exact_uhid,
                "has_strong_matches": result.has_strong_matches,
                "candidate_ids": [c.patient.id for c in result.candidates],
            },
        )
        db.commit()

    return ApiResponse[DuplicateCheckResult](
        message="Duplicate check completed",
        data=result,
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.get("", response_model=ApiResponse[list[PatientOut]])
def search_patients(
    q: str | None = Query(default=None, max_length=100, description="Search by UHID, name, or phone"),
    limit: int = Query(default=25, ge=1, le=100),
    _actor: CurrentActor = Depends(require_staff_roles("receptionist", "triage_nurse", "doctor", "admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[list[PatientOut]]:
    """Search synthetic patient records (staff only; patients cannot browse other patients)."""
    stmt = select(Patient)
    if q and q.strip():
        term = q.strip()
        norm_name = normalize_text(term)
        norm_phone = normalize_phone(term)
        conditions = [
            Patient.uhid.ilike(f"%{term}%"),
            Patient.normalized_name.contains(norm_name),
        ]
        if norm_phone:
            conditions.append(Patient.normalized_phone.contains(norm_phone))
        stmt = stmt.where(or_(*conditions))

    patients = db.scalars(stmt.order_by(Patient.created_at.desc(), Patient.id.desc()).limit(limit)).all()
    return ApiResponse[list[PatientOut]](
        message="Patients retrieved",
        data=[PatientOut.model_validate(p) for p in patients],
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.get("/{patient_id}", response_model=ApiResponse[PatientOut])
def get_patient(
    patient_id: int,
    _actor: CurrentActor = Depends(require_staff_roles("receptionist", "triage_nurse", "doctor", "admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[PatientOut]:
    """Fetch a single synthetic patient record for authorized staff."""
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found.")
    return ApiResponse[PatientOut](
        message="Patient retrieved",
        data=PatientOut.model_validate(patient),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post("", response_model=ApiResponse[PatientOut], status_code=status.HTTP_201_CREATED)
def register_patient(
    payload: PatientCreateRequest,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("receptionist", "admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[PatientOut]:
    """Register a new synthetic patient after duplicate checking."""
    dup_result = find_duplicate_candidates(
        db,
        DuplicateCheckRequest(
            uhid=payload.uhid,
            full_name=payload.full_name,
            date_of_birth=payload.date_of_birth,
            age_years=payload.age_years,
            sex=payload.sex,
            phone=payload.phone,
            emergency_contact_phone=payload.emergency_contact_phone,
        ),
    )
    if dup_result.has_exact_uhid:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A patient with this UHID already exists. Select the existing record instead.",
        )

    if dup_result.candidates:
        if not payload.confirm_new_after_duplicate_review:
            record_audit_event(
                db,
                event_type="patient_duplicate_review_required",
                actor_user_id=actor.user.id if actor.user else None,
                actor_role=actor.role,
                ip_address=get_client_ip(request),
                outcome="denied",
                details={"candidate_ids": [c.patient.id for c in dup_result.candidates]},
            )
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Found {len(dup_result.candidates)} potential duplicate patient(s). "
                    "Review candidates first or confirm new registration after manual review."
                ),
            )
        if not payload.duplicate_review_notes or len(payload.duplicate_review_notes.strip()) < 3:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Provide duplicate_review_notes documenting the manual review decision.",
            )

    uhid = normalize_uhid(payload.uhid) if payload.uhid else generate_synthetic_uhid(db)
    norm_phone = normalize_phone(payload.phone)
    computed_age = calculate_age_years(payload.date_of_birth, payload.age_years)

    patient = Patient(
        uhid=uhid,
        full_name=payload.full_name.strip(),
        normalized_name=normalize_text(payload.full_name),
        date_of_birth=payload.date_of_birth,
        age_years=computed_age,
        sex=payload.sex,
        phone=payload.phone.strip() if payload.phone else None,
        normalized_phone=norm_phone,
        address=payload.address.strip() if payload.address else None,
        preferred_language=payload.preferred_language,
        emergency_contact_name=payload.emergency_contact_name.strip() if payload.emergency_contact_name else None,
        emergency_contact_phone=payload.emergency_contact_phone.strip() if payload.emergency_contact_phone else None,
        is_synthetic=True,
        created_by_user_id=actor.user.id if actor.user else None,
    )
    db.add(patient)
    db.flush()

    if dup_result.candidates:
        record_audit_event(
            db,
            event_type="patient_duplicate_review",
            actor_user_id=actor.user.id if actor.user else None,
            actor_role=actor.role,
            target_type="patient",
            target_id=str(patient.id),
            ip_address=get_client_ip(request),
            details={
                "decision": "confirmed_distinct_patient",
                "notes": payload.duplicate_review_notes.strip() if payload.duplicate_review_notes else "",
                "reviewed_candidate_ids": [c.patient.id for c in dup_result.candidates],
            },
        )

    record_audit_event(
        db,
        event_type="patient_registered",
        actor_user_id=actor.user.id if actor.user else None,
        actor_role=actor.role,
        target_type="patient",
        target_id=str(patient.id),
        ip_address=get_client_ip(request),
        details={"uhid": patient.uhid, "preferred_language": patient.preferred_language},
    )
    db.commit()
    db.refresh(patient)
    return ApiResponse[PatientOut](
        message="Patient registered",
        data=PatientOut.model_validate(patient),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.patch("/{patient_id}", response_model=ApiResponse[PatientOut])
def update_patient(
    patient_id: int,
    payload: PatientUpdateRequest,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("receptionist", "admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[PatientOut]:
    """Update editable demographic metadata for an existing synthetic patient."""
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found.")

    if payload.full_name is not None:
        patient.full_name = payload.full_name.strip()
        patient.normalized_name = normalize_text(payload.full_name)
    if payload.date_of_birth is not None:
        patient.date_of_birth = payload.date_of_birth
    if payload.age_years is not None:
        patient.age_years = payload.age_years
    elif payload.date_of_birth is not None:
        patient.age_years = calculate_age_years(payload.date_of_birth, None)
    if payload.sex is not None:
        patient.sex = payload.sex
    if payload.phone is not None:
        patient.phone = payload.phone.strip() or None
        patient.normalized_phone = normalize_phone(payload.phone)
    if payload.address is not None:
        patient.address = payload.address.strip() or None
    if payload.preferred_language is not None:
        patient.preferred_language = payload.preferred_language
    if payload.emergency_contact_name is not None:
        patient.emergency_contact_name = payload.emergency_contact_name.strip() or None
    if payload.emergency_contact_phone is not None:
        patient.emergency_contact_phone = payload.emergency_contact_phone.strip() or None

    record_audit_event(
        db,
        event_type="patient_updated",
        actor_user_id=actor.user.id if actor.user else None,
        actor_role=actor.role,
        target_type="patient",
        target_id=str(patient.id),
        ip_address=get_client_ip(request),
        details={"updated_fields": sorted(payload.model_fields_set)},
    )
    db.commit()
    db.refresh(patient)
    return ApiResponse[PatientOut](
        message="Patient updated",
        data=PatientOut.model_validate(patient),
        meta=MetaInfo(timestamp=utc_now()),
    )
