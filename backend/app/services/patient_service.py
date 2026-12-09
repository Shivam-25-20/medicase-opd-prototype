import random
from typing import Optional, List, Tuple
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from backend.app.models.patient import Patient
from backend.app.schemas.patient import PatientCreate, PatientUpdate
from backend.app.core.audit import log_audit_event


def generate_synthetic_patient_ref(db: Session) -> str:
    """Generate a unique synthetic patient reference (e.g. SYN-P-4821)."""
    for _ in range(50):
        candidate = f"SYN-P-{random.randint(1000, 9999)}"
        exists = db.query(Patient).filter(Patient.patient_ref == candidate).first()
        if not exists:
            return candidate
    return f"SYN-P-{random.randint(10000, 99999)}"


def create_patient(db: Session, patient_in: PatientCreate) -> Patient:
    ref = patient_in.patient_ref
    if not ref:
        ref = generate_synthetic_patient_ref(db)
    else:
        # Check uniqueness if provided
        existing = db.query(Patient).filter(Patient.patient_ref == ref).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Patient reference '{ref}' already exists"
            )

    db_patient = Patient(
        patient_ref=ref,
        full_name=patient_in.full_name,
        age=patient_in.age,
        gender=patient_in.gender,
        preferred_language=patient_in.preferred_language,
        contact_phone=patient_in.contact_phone,
        emergency_contact_name=patient_in.emergency_contact_name,
        emergency_contact_phone=patient_in.emergency_contact_phone,
        is_synthetic=True
    )
    db.add(db_patient)
    db.commit()
    db.refresh(db_patient)

    log_audit_event(
        db=db,
        event_type="patient_registered",
        actor="patient",
        patient_id=db_patient.id,
        description=f"Synthetic patient registered with ref {db_patient.patient_ref}",
        metadata={"patient_ref": db_patient.patient_ref, "language": db_patient.preferred_language}
    )
    return db_patient


def get_patient(db: Session, patient_id: int) -> Patient:
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID {patient_id} not found"
        )
    return patient


def get_patient_by_ref(db: Session, patient_ref: str) -> Optional[Patient]:
    return db.query(Patient).filter(Patient.patient_ref == patient_ref).first()


def list_patients(db: Session, skip: int = 0, limit: int = 50) -> Tuple[List[Patient], int]:
    total = db.query(Patient).count()
    patients = db.query(Patient).order_by(Patient.id.desc()).offset(skip).limit(limit).all()
    return patients, total


def update_patient(db: Session, patient_id: int, patient_update: PatientUpdate) -> Patient:
    patient = get_patient(db, patient_id)
    update_data = patient_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(patient, key, value)
    db.commit()
    db.refresh(patient)
    return patient

