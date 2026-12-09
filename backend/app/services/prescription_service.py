from datetime import datetime, timezone
import random
from typing import List
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.app.core.audit import log_audit_event
from backend.app.models.appointment import Appointment, AppointmentStatus
from backend.app.models.prescription import Prescription, PrescriptionItem, PrescriptionStatus
from backend.app.models.user import DoctorProfile, User, UserRole
from backend.app.schemas.prescription import (
    PrescriptionItemOut,
    PrescriptionOut,
    PrescriptionSaveRequest,
)
from backend.app.schemas.vitals import VitalsOut


def _generate_rx_number(db: Session) -> str:
    year = datetime.now().year
    for _ in range(50):
        cand = f"RX-{year}-{random.randint(100000, 999999)}"
        if not db.query(Prescription).filter(Prescription.prescription_number == cand).first():
            return cand
    return f"RX-{year}-{random.randint(1000000, 9999999)}"


def serialize_prescription(rx: Prescription) -> PrescriptionOut:
    appt = rx.appointment
    doc = rx.doctor
    pat = rx.patient
    return PrescriptionOut(
        id=rx.id,
        prescription_number=rx.prescription_number,
        status=rx.status,
        appointment_id=rx.appointment_id,
        appointment_ref=appt.appointment_ref,
        token_number=appt.token_number,
        appointment_date=appt.date,
        encounter_id=appt.encounter.id if appt.encounter else None,
        doctor_id=rx.doctor_id,
        doctor_name=doc.user.full_name,
        doctor_qualification=doc.qualification,
        doctor_license_number=doc.license_number,
        specialty_name=doc.specialty.name if doc.specialty else None,
        room_number=doc.room_number,
        patient_id=rx.patient_id,
        patient_ref=pat.patient_ref,
        patient_name=pat.full_name,
        patient_age=pat.age,
        patient_gender=pat.gender,
        blood_group=pat.blood_group,
        diagnosis=rx.diagnosis,
        notes=rx.notes,
        follow_up_date=rx.follow_up_date,
        issued_at=rx.issued_at,
        created_at=rx.created_at,
        updated_at=rx.updated_at,
        vitals=VitalsOut.model_validate(appt.vitals) if getattr(appt, "vitals", None) else None,
        items=[PrescriptionItemOut.model_validate(it) for it in rx.items],
    )


def _assert_can_view_prescription(rx: Prescription, user: User) -> None:
    if user.role == UserRole.PATIENT.value:
        if not user.patient_profile or rx.patient_id != user.patient_profile.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot view another patient's prescription.",
            )
        if rx.status != PrescriptionStatus.ISSUED.value:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Draft prescription is not yet issued by your doctor.",
            )
        return

    if user.role == UserRole.DOCTOR.value:
        if not user.doctor_profile or rx.doctor_id != user.doctor_profile.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Prescription belongs to another doctor.",
            )
        return

    if user.role == UserRole.RECEPTION.value:
        if rx.status != PrescriptionStatus.ISSUED.value:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Reception can only view and print officially issued prescriptions.",
            )
        return

    if user.role == UserRole.SUPERADMIN.value:
        if rx.status != PrescriptionStatus.ISSUED.value:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Draft clinician prescriptions are private until issued.",
            )
        return

    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")


def get_prescription_by_id(db: Session, prescription_id: int, current_user: User) -> Prescription:
    rx = db.query(Prescription).filter(Prescription.id == prescription_id).first()
    if not rx:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prescription not found.")
    _assert_can_view_prescription(rx, current_user)
    return rx


def get_prescription_by_appointment(db: Session, appointment_id: int, current_user: User) -> Prescription:
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found.")
    if not appt.prescription:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No prescription has been created for this appointment yet.",
        )
    _assert_can_view_prescription(appt.prescription, current_user)
    return appt.prescription


def list_patient_issued_prescriptions(db: Session, patient_user: User) -> List[Prescription]:
    if not patient_user.patient_profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient profile not found.")
    return (
        db.query(Prescription)
        .filter(
            Prescription.patient_id == patient_user.patient_profile.id,
            Prescription.status == PrescriptionStatus.ISSUED.value,
        )
        .order_by(Prescription.issued_at.desc(), Prescription.id.desc())
        .all()
    )


def save_or_issue_prescription(
    db: Session,
    appointment_id: int,
    doctor: DoctorProfile,
    req: PrescriptionSaveRequest,
    client_ip: str = "unknown",
) -> Prescription:
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found.")

    if appt.doctor_id != doctor.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not the assigned physician for this appointment.",
        )

    if appt.status == AppointmentStatus.CANCELLED.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot create prescription for a cancelled appointment.",
        )

    if appt.status == AppointmentStatus.CONFIRMED.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Start or complete the consultation before saving or issuing a prescription.",
        )

    rx = appt.prescription
    if rx and rx.status == PrescriptionStatus.ISSUED.value:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Prescription {rx.prescription_number} is already issued and permanently locked.",
        )

    if req.action == "issue":
        if not req.diagnosis.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Clinical impression / diagnosis is required before issuing a prescription.",
            )
        if not req.items:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Add at least one medicine before issuing the prescription.",
            )

    is_new = rx is None
    if is_new:
        rx = Prescription(
            appointment_id=appt.id,
            doctor_id=doctor.id,
            patient_id=appt.patient_id,
            prescription_number=_generate_rx_number(db),
            status=PrescriptionStatus.DRAFT.value,
            diagnosis=req.diagnosis.strip(),
            notes=(req.notes or "").strip(),
            follow_up_date=req.follow_up_date,
        )
        db.add(rx)
        db.flush()
    else:
        rx.diagnosis = req.diagnosis.strip()
        rx.notes = (req.notes or "").strip()
        rx.follow_up_date = req.follow_up_date

    # Replace draft items cleanly
    rx.items.clear()
    db.flush()
    for item_in in req.items:
        rx.items.append(
            PrescriptionItem(
                medicine_name=item_in.medicine_name.strip(),
                dosage=item_in.dosage.strip(),
                frequency=item_in.frequency.strip(),
                duration=item_in.duration.strip(),
                instructions=(item_in.instructions or "").strip() or None,
            )
        )

    if req.action == "issue":
        rx.status = PrescriptionStatus.ISSUED.value
        rx.issued_at = datetime.now(timezone.utc)
        if appt.status == AppointmentStatus.IN_CONSULTATION.value:
            appt.status = AppointmentStatus.COMPLETED.value

    db.commit()
    db.refresh(rx)

    event_type = "prescription_issued" if rx.status == PrescriptionStatus.ISSUED.value else (
        "prescription_created" if is_new else "prescription_draft_updated"
    )
    log_audit_event(
        db=db,
        event_type=event_type,
        actor=doctor.user.role,
        user_id=doctor.user_id,
        patient_id=rx.patient_id,
        encounter_id=appt.encounter.id if appt.encounter else None,
        ip_address=client_ip,
        description=f"{rx.prescription_number} ({rx.status}) for {appt.appointment_ref}",
        metadata={"prescription_id": rx.id, "items_count": len(rx.items)},
    )
    return rx
