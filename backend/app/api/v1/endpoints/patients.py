from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from backend.app.api.deps import (
    bearer_scheme,
    enforce_patient_scope_if_present,
    enforce_patients_directory_if_present,
    require_staff,
)
from backend.app.db.database import get_db
from backend.app.models.user import User
from backend.app.schemas.common import APIResponse, PaginatedResponse
from backend.app.schemas.patient import PatientCreate, PatientUpdate, PatientResponse
from backend.app.services.patient_service import (
    create_patient,
    get_patient,
    get_patient_by_ref,
    list_patients,
    update_patient,
)

router = APIRouter()


@router.post("", response_model=APIResponse[PatientResponse], status_code=status.HTTP_201_CREATED)
def register_patient(
    patient_in: PatientCreate,
    _staff: User = Depends(require_staff),
    db: Session = Depends(get_db),
):
    patient = create_patient(db, patient_in)
    return APIResponse(
        success=True,
        message=f"Synthetic patient registered with ref {patient.patient_ref}",
        data=PatientResponse.model_validate(patient)
    )


@router.get("", response_model=APIResponse[PaginatedResponse[PatientResponse]])
def get_patients(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db)
):
    enforce_patients_directory_if_present(db, credentials)
    skip = (page - 1) * page_size
    patients, total = list_patients(db, skip=skip, limit=page_size)
    total_pages = (total + page_size - 1) // page_size if total > 0 else 1

    return APIResponse(
        success=True,
        message="Patients retrieved successfully",
        data=PaginatedResponse(
            items=[PatientResponse.model_validate(p) for p in patients],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages
        )
    )


@router.get("/{patient_id}", response_model=APIResponse[PatientResponse])
def get_patient_by_id(
    patient_id: int,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    enforce_patient_scope_if_present(db, patient_id, credentials)
    patient = get_patient(db, patient_id)
    return APIResponse(
        success=True,
        message="Patient retrieved",
        data=PatientResponse.model_validate(patient)
    )


@router.put("/{patient_id}", response_model=APIResponse[PatientResponse])
def update_patient_details(
    patient_id: int,
    patient_update: PatientUpdate,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db)
):
    enforce_patient_scope_if_present(db, patient_id, credentials)
    patient = update_patient(db, patient_id, patient_update)
    return APIResponse(
        success=True,
        message="Patient details updated",
        data=PatientResponse.model_validate(patient)
    )

