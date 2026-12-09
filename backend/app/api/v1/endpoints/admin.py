from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from backend.app.api.deps import get_client_ip, require_superadmin
from backend.app.db.database import get_db
from backend.app.models.user import User
from backend.app.schemas.admin import (
    AdminDoctorRow,
    AdminOverviewResponse,
    AdminUserRow,
    ReceptionistCreateRequest,
)
from backend.app.schemas.common import APIResponse
from backend.app.services.admin_service import (
    create_receptionist_account,
    delete_user_account,
    get_admin_overview,
    set_doctor_approval,
    toggle_user_active,
)

router = APIRouter()


@router.get("/overview", response_model=APIResponse[AdminOverviewResponse])
def admin_overview(
    _admin: User = Depends(require_superadmin),
    db: Session = Depends(get_db),
):
    data = get_admin_overview(db)
    return APIResponse(success=True, message="SuperAdmin overview retrieved", data=data)


@router.post("/receptionists", response_model=APIResponse[AdminUserRow], status_code=status.HTTP_201_CREATED)
def create_receptionist(
    req: ReceptionistCreateRequest,
    request: Request,
    admin_user: User = Depends(require_superadmin),
    db: Session = Depends(get_db),
):
    row = create_receptionist_account(
        db=db,
        req=req,
        admin_user=admin_user,
        client_ip=get_client_ip(request),
    )
    return APIResponse(success=True, message="Reception Desk account created", data=row)


@router.post("/doctors/{doctor_profile_id}/approve", response_model=APIResponse[AdminDoctorRow])
def approve_doctor(
    doctor_profile_id: int,
    request: Request,
    admin_user: User = Depends(require_superadmin),
    db: Session = Depends(get_db),
):
    row = set_doctor_approval(
        db=db,
        doctor_profile_id=doctor_profile_id,
        approve=True,
        admin_user=admin_user,
        client_ip=get_client_ip(request),
    )
    return APIResponse(success=True, message="Doctor profile approved", data=row)


@router.post("/doctors/{doctor_profile_id}/reject", response_model=APIResponse[AdminDoctorRow])
def reject_doctor(
    doctor_profile_id: int,
    request: Request,
    admin_user: User = Depends(require_superadmin),
    db: Session = Depends(get_db),
):
    row = set_doctor_approval(
        db=db,
        doctor_profile_id=doctor_profile_id,
        approve=False,
        admin_user=admin_user,
        client_ip=get_client_ip(request),
    )
    return APIResponse(success=True, message="Doctor approval revoked", data=row)


@router.post("/users/{user_id}/toggle-active", response_model=APIResponse[AdminUserRow])
def toggle_user_status(
    user_id: int,
    request: Request,
    admin_user: User = Depends(require_superadmin),
    db: Session = Depends(get_db),
):
    row = toggle_user_active(
        db=db,
        target_user_id=user_id,
        admin_user=admin_user,
        client_ip=get_client_ip(request),
    )
    return APIResponse(
        success=True,
        message=f"User {'activated' if row.is_active else 'blocked'}",
        data=row,
    )


@router.delete("/users/{user_id}", response_model=APIResponse[dict])
def delete_user(
    user_id: int,
    request: Request,
    admin_user: User = Depends(require_superadmin),
    db: Session = Depends(get_db),
):
    delete_user_account(
        db=db,
        target_user_id=user_id,
        admin_user=admin_user,
        client_ip=get_client_ip(request),
    )
    return APIResponse(success=True, message="User account deleted", data={"deleted_user_id": user_id})
