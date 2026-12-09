from datetime import date, datetime, time, timedelta, timezone
import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from backend.app.config import PLACEHOLDER_JWT_SECRET, Settings
from backend.app.core.security import (
    create_access_token,
    create_kiosk_session_token,
    decode_token,
    generate_kiosk_code,
    hash_kiosk_code,
    mask_kiosk_code,
    verify_password,
)
from backend.app.db.database import Base
from backend.app.db.seed import seed_database
from backend.app.models.appointment import (
    Appointment,
    AppointmentStatus,
    KioskVisitCode,
)
from backend.app.models.encounter import Encounter
from backend.app.models.patient import Patient
from backend.app.models.prescription import Prescription, PrescriptionStatus
from backend.app.models.user import DoctorProfile, Specialty, User, UserRole


def test_four_roles_seeded_with_argon2_hashes(db_session):
    for role in [
        UserRole.PATIENT.value,
        UserRole.DOCTOR.value,
        UserRole.RECEPTION.value,
        UserRole.SUPERADMIN.value,
    ]:
        user = db_session.query(User).filter(User.role == role).first()
        assert user is not None, f"Expected seeded user for role={role}"
        assert user.password_hash.startswith("$argon2")
        assert verify_password("TestDemoPass@2026", user.password_hash) is True
        assert verify_password("WrongPassword!", user.password_hash) is False


def test_specialties_and_doctor_approval_states(db_session):
    assert db_session.query(Specialty).count() == 6
    approved_docs = db_session.query(DoctorProfile).filter(DoctorProfile.is_approved.is_(True)).all()
    pending_docs = db_session.query(DoctorProfile).filter(DoctorProfile.is_approved.is_(False)).all()
    assert len(approved_docs) == 3
    assert len(pending_docs) == 1
    assert len(approved_docs[0].availability_rules) > 0


def test_partial_unique_appointment_slot_constraint(db_session):
    doctor = db_session.query(DoctorProfile).filter(DoctorProfile.is_approved.is_(True)).first()
    patient = db_session.query(Patient).first()
    target_date = date.today() + timedelta(days=20)
    slot_start = time(11, 0)
    slot_end = time(11, 30)

    appt1 = Appointment(
        appointment_ref="APT-TEST-0001",
        patient_id=patient.id,
        doctor_id=doctor.id,
        date=target_date,
        start_time=slot_start,
        end_time=slot_end,
        status=AppointmentStatus.CONFIRMED.value,
    )
    db_session.add(appt1)
    db_session.commit()

    # Second active appointment in the exact same doctor/date/start_time must fail
    appt_dup = Appointment(
        appointment_ref="APT-TEST-0002",
        patient_id=patient.id,
        doctor_id=doctor.id,
        date=target_date,
        start_time=slot_start,
        end_time=slot_end,
        status=AppointmentStatus.CONFIRMED.value,
    )
    db_session.add(appt_dup)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Cancelling appt1 frees the slot for a new active booking
    appt1.status = AppointmentStatus.CANCELLED.value
    db_session.commit()

    appt2 = Appointment(
        appointment_ref="APT-TEST-0003",
        patient_id=patient.id,
        doctor_id=doctor.id,
        date=target_date,
        start_time=slot_start,
        end_time=slot_end,
        status=AppointmentStatus.CONFIRMED.value,
    )
    db_session.add(appt2)
    db_session.commit()
    assert appt2.id is not None


def test_kiosk_code_hashing_and_jwt_roundtrip(db_session):
    raw_code = generate_kiosk_code()
    assert raw_code.startswith("MK-")
    assert len(raw_code) == 12
    hashed = hash_kiosk_code(raw_code)
    assert len(hashed) == 64
    assert hashed == hash_kiosk_code(raw_code.lower().replace("-", "-"))
    assert mask_kiosk_code(raw_code).startswith("MK-****-")

    appt = db_session.query(Appointment).first()
    visit_code = KioskVisitCode(
        appointment_id=appt.id,
        code_hash=hashed,
        code_hint=mask_kiosk_code(raw_code),
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
    )
    db_session.add(visit_code)
    db_session.commit()
    assert visit_code.code_hash != raw_code

    user_jwt = create_access_token(user_id=99, role="reception", email="rec@demo.local")
    claims = decode_token(user_jwt)
    assert claims["sub"] == "99"
    assert claims["role"] == "reception"

    kiosk_jwt = create_kiosk_session_token(appointment_id=appt.id, patient_id=appt.patient_id, encounter_id=1)
    kiosk_claims = decode_token(kiosk_jwt)
    assert kiosk_claims["token_type"] == "kiosk"
    assert kiosk_claims["appointment_id"] == appt.id


def test_appointment_encounter_prescription_linkage(db_session):
    issued_rx = db_session.query(Prescription).filter(Prescription.status == PrescriptionStatus.ISSUED.value).first()
    assert issued_rx is not None
    assert issued_rx.prescription_number.startswith("RX-")
    assert len(issued_rx.items) >= 1
    assert issued_rx.appointment.encounter is not None
    assert issued_rx.appointment.encounter.summary is not None


def test_catalogs_only_seed_skips_demo_users():
    eng = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=eng)
    LocalSession = sessionmaker(bind=eng)
    s = LocalSession()
    try:
        seed_database(s, catalogs_only=True)
        assert s.query(Specialty).count() == 6
        assert s.query(User).count() == 0
        assert s.query(Patient).count() == 0
    finally:
        s.close()


def test_production_rejects_placeholder_jwt_secret():
    with pytest.raises(ValueError, match="JWT_SECRET_KEY"):
        Settings(ENVIRONMENT="production", JWT_SECRET_KEY=PLACEHOLDER_JWT_SECRET)
