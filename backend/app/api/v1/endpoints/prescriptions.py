from typing import List
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from backend.app.api.deps import (
    get_client_ip,
    get_current_user,
    require_approved_doctor,
    require_patient,
)
from backend.app.core.audit import log_audit_event
from backend.app.db.database import get_db
from backend.app.models.prescription import Prescription, PrescriptionStatus
from backend.app.models.user import DoctorProfile, User
from backend.app.schemas.common import APIResponse
from backend.app.schemas.prescription import PrescriptionOut, PrescriptionSaveRequest
from backend.app.services.prescription_pdf_service import generate_prescription_pdf_bytes
from backend.app.services.prescription_service import (
    get_prescription_by_appointment,
    get_prescription_by_id,
    list_patient_issued_prescriptions,
    save_or_issue_prescription,
    serialize_prescription,
)

router = APIRouter()


@router.get("/my", response_model=APIResponse[List[PrescriptionOut]])
def my_issued_prescriptions(
    current_user: User = Depends(require_patient),
    db: Session = Depends(get_db),
):
    rows = list_patient_issued_prescriptions(db, current_user)
    return APIResponse(
        success=True,
        message="Issued patient prescriptions retrieved",
        data=[serialize_prescription(r) for r in rows],
    )


@router.get("/doctor/my", response_model=APIResponse[List[PrescriptionOut]])
def doctor_prescriptions(
    doctor: DoctorProfile = Depends(require_approved_doctor),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Prescription)
        .filter(Prescription.doctor_id == doctor.id)
        .order_by(Prescription.updated_at.desc(), Prescription.id.desc())
        .all()
    )
    return APIResponse(
        success=True,
        message="Doctor prescriptions retrieved",
        data=[serialize_prescription(r) for r in rows],
    )


@router.get("/appointment/{appointment_id}", response_model=APIResponse[PrescriptionOut])
def get_appointment_prescription(
    appointment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rx = get_prescription_by_appointment(db, appointment_id, current_user)
    return APIResponse(
        success=True,
        message="Prescription retrieved",
        data=serialize_prescription(rx),
    )


@router.put("/appointment/{appointment_id}", response_model=APIResponse[PrescriptionOut])
def save_or_issue_appointment_prescription(
    appointment_id: int,
    req: PrescriptionSaveRequest,
    request: Request,
    doctor: DoctorProfile = Depends(require_approved_doctor),
    db: Session = Depends(get_db),
):
    rx = save_or_issue_prescription(
        db=db,
        appointment_id=appointment_id,
        doctor=doctor,
        req=req,
        client_ip=get_client_ip(request),
    )
    msg = (
        f"Prescription {rx.prescription_number} officially issued and permanently locked."
        if rx.status == PrescriptionStatus.ISSUED.value
        else f"Draft prescription {rx.prescription_number} saved."
    )
    return APIResponse(success=True, message=msg, data=serialize_prescription(rx))


@router.get("/{prescription_id}", response_model=APIResponse[PrescriptionOut])
def get_prescription_detail(
    prescription_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rx = get_prescription_by_id(db, prescription_id, current_user)
    return APIResponse(
        success=True,
        message="Prescription detail retrieved",
        data=serialize_prescription(rx),
    )


@router.get("/{prescription_id}/pdf")
def download_prescription_pdf(
    prescription_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rx = get_prescription_by_id(db, prescription_id, current_user)
    if rx.status != PrescriptionStatus.ISSUED.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="PDF download and printing are permitted only for officially issued prescriptions.",
        )

    pdf_bytes = generate_prescription_pdf_bytes(rx)
    log_audit_event(
        db=db,
        event_type="prescription_pdf_downloaded",
        actor=current_user.role,
        user_id=current_user.id,
        patient_id=rx.patient_id,
        encounter_id=rx.appointment.encounter.id if rx.appointment and rx.appointment.encounter else None,
        ip_address=get_client_ip(request),
        description=f"Downloaded PDF for {rx.prescription_number}",
        metadata={"prescription_id": rx.id},
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="{rx.prescription_number}.pdf"',
        },
    )
