"""Administrator routes for departments, staff, doctors, schedules, kiosks, and audit logs."""

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import CurrentActor, get_client_ip, require_staff_roles
from app.core.security import generate_opaque_token, hash_secret
from app.db.base import utc_now
from app.db.session import get_db
from app.models.auth import AuditEvent, Role, User
from app.models.hospital import AppSetting, Department, DoctorProfile, DoctorSchedule
from app.models.intake import IntakeTemplate, IntakeTemplateVersion
from app.models.kiosk import KioskDevice
from app.rules.vital_warnings import get_vital_warning_config
from app.schemas.auth import (
    AdminDoctorCreate,
    AdminUserCreate,
    AdminUserUpdate,
    AuditEventOut,
    AuthUserOut,
    DepartmentCreate,
    DepartmentUpdate,
    DoctorProfileSummary,
    KioskDeviceCreate,
    KioskDeviceOut,
    KioskDeviceSecretOut,
    ScheduleSlotIn,
    ScheduleSlotOut,
)
from app.schemas.common import ApiResponse, MetaInfo
from app.schemas.hospital import DepartmentOut, DoctorSummaryOut, IntakeTemplateOut, IntakeTemplateVersionOut
from app.schemas.phase8 import IntakeTemplateVersionCreate
from app.schemas.triage import VitalWarningConfigUpdate
from app.services.audit import record_audit_event


router = APIRouter(tags=["Administration & Catalogs"])


def _to_user_out(user: User) -> AuthUserOut:
    doc = DoctorProfileSummary.model_validate(user.doctor_profile) if user.doctor_profile else None
    return AuthUserOut(
        id=user.id,
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        role=user.role.name,
        is_active=user.is_active,
        last_login_at=user.last_login_at,
        doctor_profile=doc,
    )


@router.get("/doctors", response_model=ApiResponse[list[DoctorSummaryOut]])
def list_doctors_for_staff(
    department_id: int | None = None,
    department_code: str | None = None,
    available_only: bool = True,
    _actor: CurrentActor = Depends(require_staff_roles("receptionist", "triage_nurse", "doctor", "admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[list[DoctorSummaryOut]]:
    """List OPD doctor profiles for reception assignment and queue management."""
    stmt = select(DoctorProfile).options(joinedload(DoctorProfile.user), joinedload(DoctorProfile.department))
    if department_id is not None:
        stmt = stmt.where(DoctorProfile.department_id == department_id)
    if department_code:
        stmt = stmt.join(Department).where(Department.code == department_code.upper())
    if available_only:
        stmt = stmt.where(DoctorProfile.is_available.is_(True))

    doctors = db.scalars(stmt.order_by(DoctorProfile.id.asc())).all()
    items = [
        DoctorSummaryOut(
            id=doc.id,
            department_id=doc.department_id,
            full_name=doc.user.full_name,
            qualification=doc.qualification,
            consultation_room=doc.consultation_room,
            slot_duration_minutes=doc.slot_duration_minutes,
            is_available=doc.is_available,
        )
        for doc in doctors
        if doc.user.is_active
    ]
    return ApiResponse[list[DoctorSummaryOut]](
        message="Doctors retrieved",
        data=items,
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.get("/admin/users", response_model=ApiResponse[list[AuthUserOut]])
def list_staff_users(
    _actor: CurrentActor = Depends(require_staff_roles("admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[list[AuthUserOut]]:
    """List staff accounts (admin only)."""
    users = db.scalars(
        select(User).options(joinedload(User.role), joinedload(User.doctor_profile)).order_by(User.id.asc())
    ).all()
    return ApiResponse[list[AuthUserOut]](
        message="Staff users retrieved",
        data=[_to_user_out(u) for u in users],
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post("/admin/users", response_model=ApiResponse[AuthUserOut], status_code=status.HTTP_201_CREATED)
def create_staff_user(
    payload: AdminUserCreate,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[AuthUserOut]:
    """Create a staff account with Argon2id password/PIN hashing (admin only)."""
    norm_username = payload.username.strip().lower()
    norm_email = payload.email.strip().lower()
    if db.scalar(select(User).where(User.username == norm_username)) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already exists.")
    if db.scalar(select(User).where(User.email == norm_email)) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already exists.")

    role = db.scalar(select(Role).where(Role.name == payload.role))
    if role is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid role specified.")

    user = User(
        username=norm_username,
        email=norm_email,
        full_name=payload.full_name.strip(),
        password_hash=hash_secret(payload.password),
        staff_pin_hash=hash_secret(payload.staff_pin) if payload.staff_pin else None,
        role_id=role.id,
        is_active=True,
    )
    db.add(user)
    db.flush()

    record_audit_event(
        db,
        event_type="admin_user_created",
        actor_user_id=actor.user.id if actor.user else None,
        actor_role=actor.role,
        target_type="user",
        target_id=str(user.id),
        ip_address=get_client_ip(request),
        details={"username": user.username, "role": role.name},
    )
    db.commit()

    loaded = db.scalar(
        select(User).options(joinedload(User.role), joinedload(User.doctor_profile)).where(User.id == user.id)
    )
    assert loaded is not None
    return ApiResponse[AuthUserOut](
        message="Staff user created",
        data=_to_user_out(loaded),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.patch("/admin/users/{user_id}", response_model=ApiResponse[AuthUserOut])
def update_staff_user(
    user_id: int,
    payload: AdminUserUpdate,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[AuthUserOut]:
    """Update a staff user's role, active status, or staff PIN (admin only)."""
    user = db.scalar(
        select(User).options(joinedload(User.role), joinedload(User.doctor_profile)).where(User.id == user_id)
    )
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.role is not None:
        new_role = db.scalar(select(Role).where(Role.name == payload.role))
        if new_role is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid role.")
        user.role_id = new_role.id
    if payload.staff_pin is not None:
        user.staff_pin_hash = hash_secret(payload.staff_pin)

    record_audit_event(
        db,
        event_type="admin_user_updated",
        actor_user_id=actor.user.id if actor.user else None,
        actor_role=actor.role,
        target_type="user",
        target_id=str(user.id),
        ip_address=get_client_ip(request),
        details={"is_active": user.is_active, "updated_fields": sorted(payload.model_fields_set)},
    )
    db.commit()

    refreshed = db.scalar(
        select(User).options(joinedload(User.role), joinedload(User.doctor_profile)).where(User.id == user.id)
    )
    assert refreshed is not None
    return ApiResponse[AuthUserOut](
        message="Staff user updated",
        data=_to_user_out(refreshed),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post("/admin/doctors", response_model=ApiResponse[DoctorProfileSummary], status_code=status.HTTP_201_CREATED)
def create_doctor_profile(
    payload: AdminDoctorCreate,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[DoctorProfileSummary]:
    """Create a doctor profile linked to a user with the doctor role (admin only)."""
    user = db.scalar(select(User).options(joinedload(User.role)).where(User.id == payload.user_id))
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    if user.role.name != "doctor":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User must hold the doctor role.")
    if db.scalar(select(DoctorProfile).where(DoctorProfile.user_id == user.id)) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Doctor profile already exists.")

    dept = db.get(Department, payload.department_id)
    if dept is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found.")

    profile = DoctorProfile(
        user_id=user.id,
        department_id=dept.id,
        registration_number=payload.registration_number,
        qualification=payload.qualification.strip(),
        consultation_room=payload.consultation_room,
        slot_duration_minutes=payload.slot_duration_minutes,
        is_available=payload.is_available,
    )
    db.add(profile)
    db.flush()

    record_audit_event(
        db,
        event_type="admin_doctor_profile_created",
        actor_user_id=actor.user.id if actor.user else None,
        actor_role=actor.role,
        target_type="doctor_profile",
        target_id=str(profile.id),
        ip_address=get_client_ip(request),
        details={"department_id": dept.id},
    )
    db.commit()
    db.refresh(profile)
    return ApiResponse[DoctorProfileSummary](
        message="Doctor profile created",
        data=DoctorProfileSummary.model_validate(profile),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.put("/admin/doctors/{doctor_id}/schedule", response_model=ApiResponse[list[ScheduleSlotOut]])
def replace_doctor_schedule(
    doctor_id: int,
    slots: list[ScheduleSlotIn],
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[list[ScheduleSlotOut]]:
    """Configure weekly OPD consultation schedule slots for a doctor (admin only)."""
    doctor = db.get(DoctorProfile, doctor_id)
    if doctor is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doctor profile not found.")

    existing = db.scalars(select(DoctorSchedule).where(DoctorSchedule.doctor_id == doctor.id)).all()
    for row in existing:
        db.delete(row)
    db.flush()

    created: list[DoctorSchedule] = []
    for slot in slots:
        row = DoctorSchedule(
            doctor_id=doctor.id,
            day_of_week=slot.day_of_week,
            start_time=slot.start_time,
            end_time=slot.end_time,
            is_active=slot.is_active,
        )
        db.add(row)
        created.append(row)
    db.flush()

    record_audit_event(
        db,
        event_type="admin_doctor_schedule_updated",
        actor_user_id=actor.user.id if actor.user else None,
        actor_role=actor.role,
        target_type="doctor_profile",
        target_id=str(doctor.id),
        ip_address=get_client_ip(request),
        details={"slots_count": len(created)},
    )
    db.commit()
    return ApiResponse[list[ScheduleSlotOut]](
        message="Doctor schedule updated",
        data=[ScheduleSlotOut.model_validate(row) for row in created],
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post("/admin/departments", response_model=ApiResponse[DepartmentOut], status_code=status.HTTP_201_CREATED)
def create_department(
    payload: DepartmentCreate,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[DepartmentOut]:
    """Create a general-hospital department (admin only)."""
    code = payload.code.strip().upper()
    if db.scalar(select(Department).where(Department.code == code)) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Department code already exists.")

    dept = Department(
        code=code,
        name=payload.name.strip(),
        name_hi=payload.name_hi.strip(),
        description=payload.description,
        room_number=payload.room_number,
        is_active=True,
    )
    db.add(dept)
    db.flush()

    record_audit_event(
        db,
        event_type="admin_department_created",
        actor_user_id=actor.user.id if actor.user else None,
        actor_role=actor.role,
        target_type="department",
        target_id=str(dept.id),
        ip_address=get_client_ip(request),
        details={"code": dept.code},
    )
    db.commit()
    db.refresh(dept)
    return ApiResponse[DepartmentOut](
        message="Department created",
        data=DepartmentOut.model_validate(dept),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.patch("/admin/departments/{department_id}", response_model=ApiResponse[DepartmentOut])
def update_department(
    department_id: int,
    payload: DepartmentUpdate,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[DepartmentOut]:
    """Update department attributes (admin only)."""
    dept = db.get(Department, department_id)
    if dept is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found.")

    if payload.name is not None:
        dept.name = payload.name.strip()
    if payload.name_hi is not None:
        dept.name_hi = payload.name_hi.strip()
    if payload.description is not None:
        dept.description = payload.description
    if payload.room_number is not None:
        dept.room_number = payload.room_number
    if payload.is_active is not None:
        dept.is_active = payload.is_active

    record_audit_event(
        db,
        event_type="admin_department_updated",
        actor_user_id=actor.user.id if actor.user else None,
        actor_role=actor.role,
        target_type="department",
        target_id=str(dept.id),
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(dept)
    return ApiResponse[DepartmentOut](
        message="Department updated",
        data=DepartmentOut.model_validate(dept),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.get("/admin/kiosks", response_model=ApiResponse[list[KioskDeviceOut]])
def list_kiosk_devices(
    _actor: CurrentActor = Depends(require_staff_roles("admin", "receptionist")),
    db: Session = Depends(get_db),
) -> ApiResponse[list[KioskDeviceOut]]:
    """List registered OPD kiosk devices."""
    devices = db.scalars(select(KioskDevice).order_by(KioskDevice.id.asc())).all()
    return ApiResponse[list[KioskDeviceOut]](
        message="Kiosk devices retrieved",
        data=[KioskDeviceOut.model_validate(d) for d in devices],
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post("/admin/kiosks", response_model=ApiResponse[KioskDeviceSecretOut], status_code=status.HTTP_201_CREATED)
def register_kiosk_device(
    payload: KioskDeviceCreate,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[KioskDeviceSecretOut]:
    """Register a kiosk device and issue a one-time revocable device secret token."""
    code = payload.device_code.strip().upper()
    if db.scalar(select(KioskDevice).where(KioskDevice.device_code == code)) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Kiosk device code already exists.")

    if payload.department_id is not None and db.get(Department, payload.department_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found.")

    raw_token = generate_opaque_token(24)
    device = KioskDevice(
        device_code=code,
        name=payload.name.strip(),
        location=payload.location.strip(),
        department_id=payload.department_id,
        device_token_hash=hash_secret(raw_token),
        is_active=True,
    )
    db.add(device)
    db.flush()

    record_audit_event(
        db,
        event_type="kiosk_device_registered",
        actor_user_id=actor.user.id if actor.user else None,
        actor_role=actor.role,
        target_type="kiosk_device",
        target_id=str(device.id),
        ip_address=get_client_ip(request),
        details={"device_code": device.device_code},
    )
    db.commit()
    db.refresh(device)

    return ApiResponse[KioskDeviceSecretOut](
        message="Kiosk device registered",
        data=KioskDeviceSecretOut(
            device=KioskDeviceOut.model_validate(device),
            device_token=raw_token,
        ),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post("/admin/kiosks/{kiosk_id}/rotate-token", response_model=ApiResponse[KioskDeviceSecretOut])
def rotate_kiosk_device_token(
    kiosk_id: int,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[KioskDeviceSecretOut]:
    """Rotate a kiosk device's authentication token (admin only)."""
    device = db.get(KioskDevice, kiosk_id)
    if device is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kiosk device not found.")
    if not device.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot rotate token for revoked kiosk.")

    raw_token = generate_opaque_token(24)
    device.device_token_hash = hash_secret(raw_token)

    record_audit_event(
        db,
        event_type="kiosk_device_token_rotated",
        actor_user_id=actor.user.id if actor.user else None,
        actor_role=actor.role,
        target_type="kiosk_device",
        target_id=str(device.id),
        ip_address=get_client_ip(request),
        details={"device_code": device.device_code},
    )
    db.commit()
    db.refresh(device)
    return ApiResponse[KioskDeviceSecretOut](
        message="Kiosk token rotated",
        data=KioskDeviceSecretOut(
            device=KioskDeviceOut.model_validate(device),
            device_token=raw_token,
        ),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post("/admin/kiosks/{kiosk_id}/revoke", response_model=ApiResponse[KioskDeviceOut])
def revoke_kiosk_device(
    kiosk_id: int,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[KioskDeviceOut]:
    """Revoke a kiosk device so it can no longer redeem check-in codes."""
    device = db.get(KioskDevice, kiosk_id)
    if device is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Kiosk device not found.")

    device.is_active = False
    device.revoked_at = utc_now()

    record_audit_event(
        db,
        event_type="kiosk_device_revoked",
        actor_user_id=actor.user.id if actor.user else None,
        actor_role=actor.role,
        target_type="kiosk_device",
        target_id=str(device.id),
        ip_address=get_client_ip(request),
        details={"device_code": device.device_code},
    )
    db.commit()
    db.refresh(device)
    return ApiResponse[KioskDeviceOut](
        message="Kiosk device revoked",
        data=KioskDeviceOut.model_validate(device),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.get("/admin/audit-events", response_model=ApiResponse[list[AuditEventOut]])
def list_audit_events(
    event_type: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    _actor: CurrentActor = Depends(require_staff_roles("admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[list[AuditEventOut]]:
    """Query recent security and workflow audit events (admin only)."""
    stmt = select(AuditEvent)
    if event_type:
        stmt = stmt.where(AuditEvent.event_type == event_type)
    events = db.scalars(stmt.order_by(AuditEvent.created_at.desc(), AuditEvent.id.desc()).limit(limit)).all()
    return ApiResponse[list[AuditEventOut]](
        message="Audit events retrieved",
        data=[AuditEventOut.model_validate(ev) for ev in events],
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.get("/admin/rules/vital-warnings", response_model=ApiResponse[dict[str, object]])
def get_vital_warning_rules_endpoint(
    _actor: CurrentActor = Depends(require_staff_roles("triage_nurse", "doctor", "admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[dict[str, object]]:
    """Return configured demonstration vital-sign warning thresholds."""
    return ApiResponse[dict[str, object]](
        message="Demonstration vital warning rules retrieved",
        data=get_vital_warning_config(db),
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.put("/admin/rules/vital-warnings", response_model=ApiResponse[dict[str, object]])
def update_vital_warning_rules_endpoint(
    payload: VitalWarningConfigUpdate,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[dict[str, object]]:
    """Update configurable demonstration vital-sign warning rules (admin only)."""
    value_json = {
        "rule_version": payload.rule_version,
        "is_demo_rule": True,
        "disclaimer": "Demonstration warning rules only. Require human clinical review.",
        "rules": [r.model_dump() for r in payload.rules],
    }
    setting = db.scalar(select(AppSetting).where(AppSetting.key == "demo_vital_warning_rules"))
    if setting is None:
        setting = AppSetting(
            key="demo_vital_warning_rules",
            description="Demonstration-only vital sign risk threshold rules.",
            value_json=value_json,
            updated_by_user_id=actor.user.id if actor.user else None,
        )
        db.add(setting)
    else:
        setting.value_json = value_json
        setting.updated_by_user_id = actor.user.id if actor.user else None

    record_audit_event(
        db,
        event_type="admin_vital_rules_updated",
        actor_user_id=actor.user.id if actor.user else None,
        actor_role=actor.role,
        target_type="app_setting",
        target_id="demo_vital_warning_rules",
        ip_address=get_client_ip(request),
        details={"rule_version": payload.rule_version, "rules_count": len(payload.rules)},
    )
    db.commit()
    return ApiResponse[dict[str, object]](
        message="Demonstration vital warning rules updated",
        data=value_json,
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.get("/admin/templates", response_model=ApiResponse[list[IntakeTemplateOut]])
def list_admin_intake_templates(
    _actor: CurrentActor = Depends(require_staff_roles("admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[list[IntakeTemplateOut]]:
    """List department intake templates with latest published version (admin only)."""
    templates = db.scalars(select(IntakeTemplate).order_by(IntakeTemplate.id.asc())).all()
    results: list[IntakeTemplateOut] = []
    for tmpl in templates:
        latest = db.scalar(
            select(IntakeTemplateVersion)
            .where(IntakeTemplateVersion.template_id == tmpl.id)
            .order_by(IntakeTemplateVersion.version_number.desc())
        )
        results.append(
            IntakeTemplateOut(
                id=tmpl.id,
                department_id=tmpl.department_id,
                code=tmpl.code,
                name=tmpl.name,
                name_hi=tmpl.name_hi,
                is_active=tmpl.is_active,
                latest_version=IntakeTemplateVersionOut.model_validate(latest) if latest else None,
            )
        )
    return ApiResponse[list[IntakeTemplateOut]](
        message="Intake templates retrieved",
        data=results,
        meta=MetaInfo(timestamp=utc_now()),
    )


@router.post(
    "/admin/templates/{template_id}/versions",
    response_model=ApiResponse[IntakeTemplateVersionOut],
    status_code=status.HTTP_201_CREATED,
)
def publish_template_version(
    template_id: int,
    payload: IntakeTemplateVersionCreate,
    request: Request,
    actor: CurrentActor = Depends(require_staff_roles("admin")),
    db: Session = Depends(get_db),
) -> ApiResponse[IntakeTemplateVersionOut]:
    """Create a new versioned intake template schema (admin only)."""
    tmpl = db.get(IntakeTemplate, template_id)
    if tmpl is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Intake template not found.")

    latest = db.scalar(
        select(IntakeTemplateVersion)
        .where(IntakeTemplateVersion.template_id == tmpl.id)
        .order_by(IntakeTemplateVersion.version_number.desc())
    )
    next_ver = (latest.version_number + 1) if latest else 1
    version_row = IntakeTemplateVersion(
        template_id=tmpl.id,
        version_number=next_ver,
        schema_json=payload.template_schema,
        is_published=payload.is_published,
        created_by_user_id=actor.user.id if actor.user else None,
    )
    db.add(version_row)
    db.flush()

    record_audit_event(
        db,
        event_type="admin_template_version_created",
        actor_user_id=actor.user.id if actor.user else None,
        actor_role=actor.role,
        target_type="intake_template_version",
        target_id=str(version_row.id),
        ip_address=get_client_ip(request),
        details={"template_id": tmpl.id, "version_number": next_ver},
    )
    db.commit()
    db.refresh(version_row)
    return ApiResponse[IntakeTemplateVersionOut](
        message="Intake template version published",
        data=IntakeTemplateVersionOut.model_validate(version_row),
        meta=MetaInfo(timestamp=utc_now()),
    )
