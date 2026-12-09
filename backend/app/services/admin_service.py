from datetime import datetime, timezone
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.app.core.audit import log_audit_event
from backend.app.core.security import hash_password
from backend.app.models.appointment import Appointment, IntakeStatus
from backend.app.models.audit import AuditEvent
from backend.app.models.patient import Patient
from backend.app.models.prescription import Prescription, PrescriptionStatus
from backend.app.models.user import DoctorProfile, User, UserRole
from backend.app.schemas.admin import (
    AdminDoctorRow,
    AdminMetricsOut,
    AdminOverviewResponse,
    AdminUserRow,
    AuditLogRow,
    ReceptionistCreateRequest,
)


def _to_doctor_row(dp: DoctorProfile) -> AdminDoctorRow:
    return AdminDoctorRow(
        doctor_profile_id=dp.id,
        user_id=dp.user_id,
        email=dp.user.email,
        full_name=dp.user.full_name,
        specialty_name=dp.specialty.name if dp.specialty else None,
        qualification=dp.qualification,
        license_number=dp.license_number,
        experience_years=dp.experience_years,
        fees=dp.fees,
        room_number=dp.room_number,
        is_approved=dp.is_approved,
        is_active=dp.user.is_active,
        approved_at=dp.approved_at,
        created_at=dp.created_at,
    )


def _to_user_row(u: User) -> AdminUserRow:
    return AdminUserRow(
        id=u.id,
        email=u.email,
        full_name=u.full_name,
        role=u.role,
        is_active=u.is_active,
        must_change_password=u.must_change_password,
        created_at=u.created_at,
    )


def get_admin_overview(db: Session) -> AdminOverviewResponse:
    total_patients = db.query(Patient).count()
    approved_doctors = db.query(DoctorProfile).filter(DoctorProfile.is_approved.is_(True)).count()
    pending_doctors_q = (
        db.query(DoctorProfile)
        .filter(DoctorProfile.is_approved.is_(False))
        .order_by(DoctorProfile.created_at.desc())
        .all()
    )
    all_doctors_q = db.query(DoctorProfile).order_by(DoctorProfile.created_at.desc()).all()
    reception_q = (
        db.query(User)
        .filter(User.role == UserRole.RECEPTION.value)
        .order_by(User.created_at.desc())
        .all()
    )
    patients_q = (
        db.query(User)
        .filter(User.role == UserRole.PATIENT.value)
        .order_by(User.created_at.desc())
        .limit(50)
        .all()
    )
    total_appointments = db.query(Appointment).count()
    summaries_ready = db.query(Appointment).filter(
        Appointment.intake_status == IntakeStatus.SUMMARY_READY.value
    ).count()
    prescriptions_issued = db.query(Prescription).filter(
        Prescription.status == PrescriptionStatus.ISSUED.value
    ).count()
    audit_logs = db.query(AuditEvent).order_by(AuditEvent.timestamp.desc()).limit(25).all()

    return AdminOverviewResponse(
        metrics=AdminMetricsOut(
            total_patients=total_patients,
            approved_doctors=approved_doctors,
            pending_doctors=len(pending_doctors_q),
            reception_staff=len(reception_q),
            total_appointments=total_appointments,
            summaries_ready=summaries_ready,
            prescriptions_issued=prescriptions_issued,
        ),
        pending_doctors=[_to_doctor_row(dp) for dp in pending_doctors_q],
        all_doctors=[_to_doctor_row(dp) for dp in all_doctors_q],
        receptionists=[_to_user_row(u) for u in reception_q],
        patients=[_to_user_row(u) for u in patients_q],
        recent_audit_logs=[AuditLogRow.model_validate(a) for a in audit_logs],
    )


def create_receptionist_account(
    db: Session,
    req: ReceptionistCreateRequest,
    admin_user: User,
    client_ip: str = "unknown",
) -> AdminUserRow:
    norm_email = req.email.strip().lower()
    if db.query(User).filter(User.email == norm_email).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    rec_user = User(
        email=norm_email,
        password_hash=hash_password(req.password),
        full_name=req.full_name.strip(),
        role=UserRole.RECEPTION.value,
        is_active=True,
        must_change_password=req.must_change_password,
        created_by_id=admin_user.id,
    )
    db.add(rec_user)
    db.commit()
    db.refresh(rec_user)

    log_audit_event(
        db=db,
        event_type="admin_created_receptionist",
        actor=UserRole.SUPERADMIN.value,
        user_id=admin_user.id,
        ip_address=client_ip,
        description=f"SuperAdmin created Reception Desk account ({norm_email})",
        metadata={"target_user_id": rec_user.id},
    )
    return _to_user_row(rec_user)


def set_doctor_approval(
    db: Session,
    doctor_profile_id: int,
    approve: bool,
    admin_user: User,
    client_ip: str = "unknown",
) -> AdminDoctorRow:
    dp = db.query(DoctorProfile).filter(DoctorProfile.id == doctor_profile_id).first()
    if not dp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doctor profile not found.",
        )

    dp.is_approved = approve
    dp.approved_at = datetime.now(timezone.utc) if approve else None
    db.commit()
    db.refresh(dp)

    log_audit_event(
        db=db,
        event_type="admin_doctor_approved" if approve else "admin_doctor_rejected",
        actor=UserRole.SUPERADMIN.value,
        user_id=admin_user.id,
        ip_address=client_ip,
        description=f"SuperAdmin {'approved' if approve else 'revoked'} doctor {dp.license_number}",
        metadata={"doctor_profile_id": dp.id},
    )
    return _to_doctor_row(dp)


def toggle_user_active(
    db: Session,
    target_user_id: int,
    admin_user: User,
    client_ip: str = "unknown",
) -> AdminUserRow:
    if target_user_id == admin_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="SuperAdmin cannot block their own account.",
        )

    target = db.query(User).filter(User.id == target_user_id).first()
    if not target:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )
    if target.role == UserRole.SUPERADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot block another SuperAdmin account.",
        )

    target.is_active = not target.is_active
    db.commit()
    db.refresh(target)

    log_audit_event(
        db=db,
        event_type="admin_user_unblocked" if target.is_active else "admin_user_blocked",
        actor=UserRole.SUPERADMIN.value,
        user_id=admin_user.id,
        ip_address=client_ip,
        description=f"SuperAdmin {'activated' if target.is_active else 'blocked'} {target.email}",
        metadata={"target_user_id": target.id, "role": target.role},
    )
    return _to_user_row(target)


def delete_user_account(
    db: Session,
    target_user_id: int,
    admin_user: User,
    client_ip: str = "unknown",
) -> None:
    if target_user_id == admin_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="SuperAdmin cannot delete their own account.",
        )

    target = db.query(User).filter(User.id == target_user_id).first()
    if not target:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )
    if target.role == UserRole.SUPERADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete another SuperAdmin account.",
        )

    target_email = target.email
    target_role = target.role
    if target.patient_profile is not None:
        db.delete(target.patient_profile)
        db.flush()
    db.delete(target)
    db.commit()

    log_audit_event(
        db=db,
        event_type="admin_user_deleted",
        actor=UserRole.SUPERADMIN.value,
        user_id=admin_user.id,
        ip_address=client_ip,
        description=f"SuperAdmin deleted user {target_email} ({target_role})",
    )
