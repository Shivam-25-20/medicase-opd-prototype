from datetime import datetime, timezone
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.app.core.audit import log_audit_event
from backend.app.core.rate_limit import login_rate_limiter
from backend.app.core.security import create_access_token, hash_password, verify_password
from backend.app.models.patient import Patient
from backend.app.models.user import DoctorProfile, Specialty, User, UserRole
from backend.app.schemas.auth import (
    DoctorProfileBrief,
    DoctorRegisterRequest,
    PatientProfileBrief,
    PatientRegisterRequest,
    TokenResponse,
    UserOut,
)
from backend.app.services.patient_service import generate_synthetic_patient_ref


def serialize_user(user: User) -> UserOut:
    patient_brief = None
    if user.patient_profile:
        patient_brief = PatientProfileBrief(
            id=user.patient_profile.id,
            patient_ref=user.patient_profile.patient_ref,
            age=user.patient_profile.age,
            gender=user.patient_profile.gender,
            preferred_language=user.patient_profile.preferred_language,
            blood_group=user.patient_profile.blood_group,
            contact_phone=user.patient_profile.contact_phone,
        )

    doctor_brief = None
    if user.doctor_profile:
        dp = user.doctor_profile
        doctor_brief = DoctorProfileBrief(
            id=dp.id,
            specialty_id=dp.specialty_id,
            specialty_name=dp.specialty.name if dp.specialty else None,
            qualification=dp.qualification,
            license_number=dp.license_number,
            experience_years=dp.experience_years,
            fees=dp.fees,
            room_number=dp.room_number,
            is_approved=dp.is_approved,
        )

    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        is_active=user.is_active,
        must_change_password=user.must_change_password,
        created_at=user.created_at,
        patient_profile=patient_brief,
        doctor_profile=doctor_brief,
    )


def authenticate_user(
    db: Session,
    email: str,
    password: str,
    client_ip: str = "unknown",
) -> TokenResponse:
    norm_email = email.strip().lower()
    retry_after = login_rate_limiter.check_blocked(norm_email, client_ip)
    if retry_after > 0:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many failed login attempts. Try again in {max(1, retry_after // 60)} minute(s).",
        )

    user = db.query(User).filter(User.email == norm_email).first()
    if not user or not verify_password(password, user.password_hash):
        remaining = login_rate_limiter.record_failure(norm_email, client_ip)
        log_audit_event(
            db=db,
            event_type="auth_login_failed",
            actor="system",
            ip_address=client_ip,
            description=f"Failed login attempt for {norm_email}",
            metadata={"remaining_attempts": remaining},
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been blocked by an administrator.",
        )

    login_rate_limiter.reset(norm_email, client_ip)
    token = create_access_token(user_id=user.id, role=user.role, email=user.email)

    log_audit_event(
        db=db,
        event_type="auth_login_success",
        actor=user.role,
        user_id=user.id,
        ip_address=client_ip,
        description=f"User {user.email} signed in ({user.role})",
    )
    return TokenResponse(access_token=token, user=serialize_user(user))


def register_patient_account(
    db: Session,
    req: PatientRegisterRequest,
    client_ip: str = "unknown",
) -> TokenResponse:
    norm_email = req.email.strip().lower()
    if db.query(User).filter(User.email == norm_email).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=norm_email,
        password_hash=hash_password(req.password),
        full_name=req.full_name.strip(),
        role=UserRole.PATIENT.value,
        is_active=True,
        must_change_password=False,
    )
    db.add(user)
    db.flush()

    patient = Patient(
        user_id=user.id,
        patient_ref=generate_synthetic_patient_ref(db),
        full_name=req.full_name.strip(),
        age=req.age,
        gender=req.gender,
        preferred_language=req.preferred_language,
        blood_group=req.blood_group,
        contact_phone=req.contact_phone,
        address=req.address,
        emergency_contact_name=req.emergency_contact_name,
        emergency_contact_phone=req.emergency_contact_phone,
        is_synthetic=True,
    )
    db.add(patient)
    db.commit()
    db.refresh(user)

    log_audit_event(
        db=db,
        event_type="patient_account_registered",
        actor=UserRole.PATIENT.value,
        user_id=user.id,
        patient_id=patient.id,
        ip_address=client_ip,
        description=f"Patient portal account registered ({patient.patient_ref})",
    )

    token = create_access_token(user_id=user.id, role=user.role, email=user.email)
    return TokenResponse(access_token=token, user=serialize_user(user))


def register_doctor_account(
    db: Session,
    req: DoctorRegisterRequest,
    client_ip: str = "unknown",
) -> UserOut:
    norm_email = req.email.strip().lower()
    if db.query(User).filter(User.email == norm_email).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    clean_license = req.license_number.strip().upper()
    if db.query(DoctorProfile).filter(DoctorProfile.license_number == clean_license).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A doctor profile with this medical license number already exists.",
        )

    specialty = db.query(Specialty).filter(Specialty.id == req.specialty_id).first()
    if not specialty:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Selected clinical specialty does not exist.",
        )

    user = User(
        email=norm_email,
        password_hash=hash_password(req.password),
        full_name=req.full_name.strip(),
        role=UserRole.DOCTOR.value,
        is_active=True,
        must_change_password=False,
    )
    db.add(user)
    db.flush()

    profile = DoctorProfile(
        user_id=user.id,
        specialty_id=specialty.id,
        qualification=req.qualification.strip(),
        license_number=clean_license,
        experience_years=req.experience_years,
        fees=req.fees,
        room_number=req.room_number.strip() if req.room_number else None,
        bio=req.bio.strip() if req.bio else None,
        is_approved=False,
        approved_at=None,
    )
    db.add(profile)
    db.commit()
    db.refresh(user)

    log_audit_event(
        db=db,
        event_type="doctor_registration_submitted",
        actor=UserRole.DOCTOR.value,
        user_id=user.id,
        ip_address=client_ip,
        description=f"Doctor registration submitted pending SuperAdmin approval ({clean_license})",
    )

    return serialize_user(user)


def change_user_password(
    db: Session,
    user: User,
    current_password: str,
    new_password: str,
    client_ip: str = "unknown",
) -> UserOut:
    if not verify_password(current_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )

    user.password_hash = hash_password(new_password)
    user.must_change_password = False
    user.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)

    log_audit_event(
        db=db,
        event_type="auth_password_changed",
        actor=user.role,
        user_id=user.id,
        ip_address=client_ip,
        description=f"Password updated for user {user.email}",
    )
    return serialize_user(user)
