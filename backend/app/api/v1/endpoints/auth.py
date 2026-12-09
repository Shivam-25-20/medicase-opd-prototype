from typing import List
from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from backend.app.api.deps import get_client_ip, get_current_user
from backend.app.db.database import get_db
from backend.app.models.user import Specialty, User
from backend.app.schemas.auth import (
    ChangePasswordRequest,
    DoctorRegisterRequest,
    LoginRequest,
    PatientRegisterRequest,
    SpecialtyOut,
    TokenResponse,
    UserOut,
)
from backend.app.schemas.common import APIResponse
from backend.app.services.auth_service import (
    authenticate_user,
    change_user_password,
    register_doctor_account,
    register_patient_account,
    serialize_user,
)

router = APIRouter()


@router.get("/specialties", response_model=APIResponse[List[SpecialtyOut]])
def list_specialties(db: Session = Depends(get_db)):
    rows = db.query(Specialty).order_by(Specialty.name.asc()).all()
    return APIResponse(
        success=True,
        message="Clinical specialties retrieved",
        data=[SpecialtyOut.model_validate(s) for s in rows],
    )


@router.post("/login", response_model=APIResponse[TokenResponse])
def login(
    req: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    data = authenticate_user(db, req.email, req.password, client_ip=get_client_ip(request))
    return APIResponse(success=True, message="Signed in successfully", data=data)


@router.post("/register/patient", response_model=APIResponse[TokenResponse], status_code=status.HTTP_201_CREATED)
def register_patient(
    req: PatientRegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    data = register_patient_account(db, req, client_ip=get_client_ip(request))
    return APIResponse(success=True, message="Patient account registered", data=data)


@router.post("/register/doctor", response_model=APIResponse[UserOut], status_code=status.HTTP_201_CREATED)
def register_doctor(
    req: DoctorRegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    user_out = register_doctor_account(db, req, client_ip=get_client_ip(request))
    return APIResponse(
        success=True,
        message="Doctor registration submitted. Awaiting SuperAdmin approval.",
        data=user_out,
    )


@router.get("/me", response_model=APIResponse[UserOut])
def get_me(current_user: User = Depends(get_current_user)):
    return APIResponse(
        success=True,
        message="Authenticated user profile retrieved",
        data=serialize_user(current_user),
    )


@router.post("/change-password", response_model=APIResponse[UserOut])
def change_password(
    req: ChangePasswordRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    updated = change_user_password(
        db=db,
        user=current_user,
        current_password=req.current_password,
        new_password=req.new_password,
        client_ip=get_client_ip(request),
    )
    return APIResponse(success=True, message="Password updated successfully", data=updated)
