"""Deterministic Synthetic Seed Data Generator for MediCare Integrated.

DISCLAIMER:
All users, patient names, licenses, and clinical narratives in this file are
100% FICTIONAL and SYNTHETIC, constructed strictly for local academic evaluation.
In production (`ENVIRONMENT=production`), startup seeds only reference specialty catalogs;
no demo users or synthetic patients are created automatically unless explicitly seeded via CLI with a secret password.
"""

import argparse
import json
import secrets
from datetime import date, datetime, time, timedelta, timezone
from sqlalchemy.orm import Session

from backend.app.config import settings
from backend.app.core.security import hash_password
from backend.app.db.database import Base, SessionLocal, engine
from backend.app.models.appointment import (
    Appointment,
    AppointmentStatus,
    AvailabilityRule,
    BookingChannel,
    IntakeStatus,
)
from backend.app.models.audit import AuditEvent
from backend.app.models.consent import Consent
from backend.app.models.document import DocumentExtraction, MedicalDocument
from backend.app.models.encounter import Encounter
from backend.app.models.interview import InterviewAnswer
from backend.app.models.patient import Patient
from backend.app.models.prescription import Prescription, PrescriptionItem, PrescriptionStatus
from backend.app.models.summary import ClinicalSummary, SummaryRevision
from backend.app.models.user import DoctorProfile, Specialty, User, UserRole
from backend.app.rules.red_flags import evaluate_answers_for_red_flags
from backend.app.schemas.consent import CONSENT_TEMPLATES
from backend.app.services.demo_summary_generator import build_deterministic_demo_summary


SPECIALTIES_SEED = [
    {"name": "General Medicine", "slug": "general-medicine", "description": "Adult primary outpatient evaluation for acute and chronic medical complaints."},
    {"name": "Cardiology", "slug": "cardiology", "description": "Cardiovascular symptom evaluation, hypertension, and chest discomfort follow-up."},
    {"name": "Orthopedics", "slug": "orthopedics", "description": "Musculoskeletal, joint mobility, and back pain outpatient consultations."},
    {"name": "Pediatrics", "slug": "pediatrics", "description": "Outpatient consultation for children and adolescents."},
    {"name": "Dermatology", "slug": "dermatology", "description": "Skin, hair, and nail outpatient consultations."},
    {"name": "ENT (Ear, Nose & Throat)", "slug": "ent", "description": "Outpatient evaluation for ear, nasal, sinus, and throat complaints."},
]


def seed_catalogs(db: Session) -> dict[str, Specialty]:
    """Seed safe non-PHI reference specialty catalog rows."""
    Base.metadata.create_all(bind=engine)
    catalog_map: dict[str, Specialty] = {}
    for spec_data in SPECIALTIES_SEED:
        spec = db.query(Specialty).filter(Specialty.slug == spec_data["slug"]).first()
        if not spec:
            spec = Specialty(
                name=spec_data["name"],
                slug=spec_data["slug"],
                description=spec_data["description"],
            )
            db.add(spec)
            db.flush()
        catalog_map[spec_data["slug"]] = spec
    db.commit()
    return catalog_map


def seed_database(db: Session, *, catalogs_only: bool = False, allow_explicit_demo_seed: bool = False) -> None:
    """Populate reference catalogs and (in dev/test or explicit CLI seed) synthetic demo records."""
    specialties = seed_catalogs(db)

    if catalogs_only or (settings.ENVIRONMENT == "production" and not allow_explicit_demo_seed):
        print("Catalogs ensured (production/catalogs-only mode skips demo user creation).")
        return

    if db.query(User).count() > 0 or db.query(Patient).count() > 0:
        print("Database already contains users or patients. Skipping demo seed.")
        return

    demo_password = settings.SEED_DEMO_PASSWORD.strip()
    generated_ephemeral = False
    if not demo_password:
        if settings.ENVIRONMENT == "production":
            raise ValueError("SEED_DEMO_PASSWORD (8+ chars) must be explicitly set to seed synthetic demo accounts in production.")
        demo_password = secrets.token_urlsafe(12)
        generated_ephemeral = True
    elif len(demo_password) < 8:
        raise ValueError("SEED_DEMO_PASSWORD must be at least 8 characters.")

    pw_hash = hash_password(demo_password)
    now = datetime.now(timezone.utc)
    today = date.today()

    print("Seeding synthetic 4-role academic demo dataset into MediCare Integrated...")

    # 1. SuperAdmin & Reception Desk (Local evaluation only)
    superadmin = User(
        email="superadmin@medicare.demo",
        password_hash=pw_hash,
        full_name="Arjun Deshmukh (Demo SuperAdmin)",
        role=UserRole.SUPERADMIN.value,
        is_active=True,
    )
    reception = User(
        email="reception@medicare.demo",
        password_hash=pw_hash,
        full_name="Neha Kapoor (Demo Receptionist)",
        role=UserRole.RECEPTION.value,
        is_active=True,
    )
    db.add_all([superadmin, reception])
    db.flush()

    # 2. Doctors (3 approved + 1 pending SuperAdmin review)
    doctors_seed = [
        {
            "email": "dr.sharma@medicare.demo",
            "name": "Dr. Ananya Sharma (Demo)",
            "slug": "general-medicine",
            "qual": "MBBS, MD (General Medicine)",
            "lic": "DEMO-MCI-10041",
            "exp": 11,
            "fees": 500.0,
            "room": "OPD-101",
            "approved": True,
        },
        {
            "email": "dr.mehta@medicare.demo",
            "name": "Dr. Vikram Mehta (Demo)",
            "slug": "cardiology",
            "qual": "MBBS, MD, DM (Cardiology)",
            "lic": "DEMO-MCI-10082",
            "exp": 15,
            "fees": 800.0,
            "room": "OPD-204",
            "approved": True,
        },
        {
            "email": "dr.rao@medicare.demo",
            "name": "Dr. Kavita Rao (Demo)",
            "slug": "orthopedics",
            "qual": "MBBS, MS (Orthopedics)",
            "lic": "DEMO-MCI-10119",
            "exp": 9,
            "fees": 600.0,
            "room": "OPD-108",
            "approved": True,
        },
        {
            "email": "dr.pending@medicare.demo",
            "name": "Dr. Rohan Verma (Pending Demo)",
            "slug": "ent",
            "qual": "MBBS, MS (ENT)",
            "lic": "DEMO-MCI-10999",
            "exp": 4,
            "fees": 450.0,
            "room": "OPD-112",
            "approved": False,
        },
    ]

    approved_doctors: list[DoctorProfile] = []
    for d in doctors_seed:
        doc_user = User(
            email=d["email"],
            password_hash=pw_hash,
            full_name=d["name"],
            role=UserRole.DOCTOR.value,
            is_active=True,
        )
        db.add(doc_user)
        db.flush()

        doc_profile = DoctorProfile(
            user_id=doc_user.id,
            specialty_id=specialties[d["slug"]].id,
            qualification=d["qual"],
            license_number=d["lic"],
            experience_years=d["exp"],
            fees=d["fees"],
            room_number=d["room"],
            bio="Synthetic clinician profile for educational prototype workflow evaluation.",
            is_approved=d["approved"],
            approved_at=now if d["approved"] else None,
        )
        db.add(doc_profile)
        db.flush()

        if d["approved"]:
            approved_doctors.append(doc_profile)
            # Weekly morning + afternoon availability slots (Mon-Sun for uninterrupted local demo)
            for dow in range(7):
                db.add(AvailabilityRule(
                    doctor_id=doc_profile.id,
                    day_of_week=dow,
                    start_time=time(9, 0),
                    end_time=time(13, 0),
                    slot_duration_mins=15,
                    is_active=True,
                ))
                db.add(AvailabilityRule(
                    doctor_id=doc_profile.id,
                    day_of_week=dow,
                    start_time=time(14, 0),
                    end_time=time(17, 30),
                    slot_duration_mins=15,
                    is_active=True,
                ))
    db.flush()

    # 3. 10 Synthetic Patients + Appointments + Encounters + Summaries + Prescriptions
    seed_patients_data = [
        {
            "ref": "SYN-P-1001", "email": "patient1@medicare.demo", "name": "Rajesh Kumar Sharma (Synthetic)",
            "age": 48, "gender": "Male", "lang": "hi", "phone": "98765-01001", "em_name": "Kavita Sharma", "em_phone": "98765-01002",
            "scenario": "viral_fever", "has_doc": True, "doc_type": "lab_report",
            "doc_text": "CBC Report: Hemoglobin 13.8 g/dL, TLC 11,200 /cu.mm (Mild leukocytosis), Platelets 2.2 Lakh/cu.mm.",
            "emergency": False, "doc_idx": 0, "appt_status": AppointmentStatus.COMPLETED.value, "has_rx": True, "rx_issued": True,
        },
        {
            "ref": "SYN-P-1002", "email": "patient2@medicare.demo", "name": "Priya Elizabeth Nair (Synthetic)",
            "age": 34, "gender": "Female", "lang": "en", "phone": "98765-01003", "em_name": "Rohan Nair", "em_phone": "98765-01004",
            "scenario": "chest_pain_emergency", "has_doc": False,
            "emergency": True, "emergency_kw": "chest pain with breathing difficulty and sweating",
            "doc_idx": 1, "appt_status": AppointmentStatus.CONFIRMED.value,
        },
        {
            "ref": "SYN-P-1003", "email": "patient3@medicare.demo", "name": "Sunita Devi (Synthetic)",
            "age": 62, "gender": "Female", "lang": "hi", "phone": "98765-01005", "em_name": "Manoj Kumar", "em_phone": "98765-01006",
            "scenario": "knee_osteoarthritis", "has_doc": True, "doc_type": "prescription",
            "doc_text": "Rx: Tab Paracetamol 650mg SOS, Tab Calcium Carbonate 500mg + Vitamin D3 OD, Topical Diclofenac Gel BD.",
            "emergency": False, "doc_idx": 2, "appt_status": AppointmentStatus.COMPLETED.value, "has_rx": True, "rx_issued": False,
        },
        {
            "ref": "SYN-P-1004", "email": "patient4@medicare.demo", "name": "Amit Vikram Patel (Synthetic)",
            "age": 45, "gender": "Male", "lang": "en", "phone": "98765-01007", "em_name": "Bhavna Patel", "em_phone": "98765-01008",
            "scenario": "stroke_symptoms_emergency", "has_doc": False,
            "emergency": True, "emergency_kw": "facial drooping and sudden weakness with slurred speech",
            "doc_idx": 0, "appt_status": AppointmentStatus.CONFIRMED.value,
        },
        {
            "ref": "SYN-P-1005", "email": "patient5@medicare.demo", "name": "Mohammed Farooq Khan (Synthetic)",
            "age": 56, "gender": "Male", "lang": "en", "phone": "98765-01009", "em_name": "Zainab Khan", "em_phone": "98765-01010",
            "scenario": "diabetes_hypertension", "has_doc": True, "doc_type": "lab_report",
            "doc_text": "HbA1c: 7.9%. Fasting Blood Glucose: 142 mg/dL. Serum Creatinine: 1.0 mg/dL.",
            "emergency": False, "status_reviewed": True, "doc_idx": 0, "appt_status": AppointmentStatus.IN_CONSULTATION.value,
        },
        {
            "ref": "SYN-P-1006", "email": "patient6@medicare.demo", "name": "Ananya Sen (Synthetic)",
            "age": 28, "gender": "Female", "lang": "en", "phone": "98765-01011", "em_name": "Sourav Sen", "em_phone": "98765-01012",
            "scenario": "abdominal_acidity", "has_doc": False, "emergency": False, "in_progress": True,
            "doc_idx": 0, "appt_status": AppointmentStatus.CONFIRMED.value,
        },
        {
            "ref": "SYN-P-1007", "email": "patient7@medicare.demo", "name": "Ramesh Chandra Verma (Synthetic)",
            "age": 68, "gender": "Male", "lang": "hi", "phone": "98765-01013", "em_name": "Suresh Verma", "em_phone": "98765-01014",
            "scenario": "chronic_cough_copd", "has_doc": True, "doc_type": "discharge_summary",
            "doc_text": "Discharge Summary: Treated for COPD exacerbation. Discharged on Inhaler Formoterol+Budesonide 2 puffs BD.",
            "emergency": False, "doc_idx": 1, "appt_status": AppointmentStatus.CONFIRMED.value,
        },
        {
            "ref": "SYN-P-1008", "email": "patient8@medicare.demo", "name": "Meena Kumari (Synthetic)",
            "age": 40, "gender": "Female", "lang": "hi", "phone": "98765-01015", "em_name": "Rakesh Meena", "em_phone": "98765-01016",
            "scenario": "fatigue_anemia", "has_doc": False, "emergency": False,
            "doc_idx": 2, "appt_status": AppointmentStatus.CONFIRMED.value,
        },
        {
            "ref": "SYN-P-1009", "email": "patient9@medicare.demo", "name": "Vikramaditya Singh (Synthetic)",
            "age": 52, "gender": "Male", "lang": "en", "phone": "98765-01017", "em_name": "Geeta Singh", "em_phone": "98765-01018",
            "scenario": "hypertension_missing_meds", "has_doc": False, "emergency": False,
            "doc_idx": 1, "appt_status": AppointmentStatus.CONFIRMED.value,
        },
        {
            "ref": "SYN-P-1010", "email": "patient10@medicare.demo", "name": "Deepa Joshi (Synthetic)",
            "age": 36, "gender": "Female", "lang": "hi", "phone": "98765-01019", "em_name": "Alok Joshi", "em_phone": "98765-01020",
            "scenario": "hemoptysis_emergency", "has_doc": False,
            "emergency": True, "emergency_kw": "coughing blood with severe chest tightness",
            "doc_idx": 0, "appt_status": AppointmentStatus.CONFIRMED.value,
        },
    ]

    for idx, p_data in enumerate(seed_patients_data):
        patient_user = User(
            email=p_data["email"],
            password_hash=pw_hash,
            full_name=p_data["name"],
            role=UserRole.PATIENT.value,
            is_active=True,
        )
        db.add(patient_user)
        db.flush()

        patient = Patient(
            user_id=patient_user.id,
            patient_ref=p_data["ref"],
            full_name=p_data["name"],
            age=p_data["age"],
            gender=p_data["gender"],
            preferred_language=p_data["lang"],
            blood_group=["B+", "O+", "A+", "AB+"][idx % 4],
            contact_phone=p_data["phone"],
            emergency_contact_name=p_data["em_name"],
            emergency_contact_phone=p_data["em_phone"],
            is_synthetic=True,
            created_at=now - timedelta(days=10 - idx, hours=3),
        )
        db.add(patient)
        db.flush()

        doc_profile = approved_doctors[p_data["doc_idx"]]
        if idx < 8:
            slot_dt = datetime.combine(today, time(9, 0)) + timedelta(minutes=idx * 30)
        else:
            slot_dt = datetime.combine(today, time(14, 0)) + timedelta(minutes=(idx - 8) * 30)
        slot_start = slot_dt.time()
        slot_end = (slot_dt + timedelta(minutes=30)).time()
        appt_date = today - timedelta(days=max(0, 4 - idx)) if p_data["appt_status"] == AppointmentStatus.COMPLETED.value else today
        enc_status = "in_progress" if p_data.get("in_progress") else "completed"

        appointment = Appointment(
            appointment_ref=f"APT-2026-00{idx + 1:02d}",
            patient_id=patient.id,
            doctor_id=doc_profile.id,
            booked_by_user_id=reception.id if idx % 2 == 0 else patient_user.id,
            booking_channel=BookingChannel.RECEPTION.value if idx % 2 == 0 else BookingChannel.ONLINE.value,
            date=appt_date,
            start_time=slot_start,
            end_time=slot_end,
            status=p_data["appt_status"],
            intake_status=IntakeStatus.IN_PROGRESS.value if enc_status == "in_progress" else IntakeStatus.SUMMARY_READY.value,
            token_number=f"OPD-{idx + 1:03d}",
            reason=p_data["scenario"].replace("_", " ").title(),
        )
        db.add(appointment)
        db.flush()

        consent_text = CONSENT_TEMPLATES[p_data["lang"]]["intake_and_history"]
        consent = Consent(
            patient_id=patient.id,
            consent_type="intake_and_history",
            status="granted",
            language=p_data["lang"],
            consent_text=consent_text,
            created_at=patient.created_at,
        )
        db.add(consent)
        db.flush()

        duration_s = 480 + idx * 45
        encounter = Encounter(
            encounter_ref=f"ENC-2026-00{idx + 1:02d}",
            patient_id=patient.id,
            appointment_id=appointment.id,
            intake_channel="kiosk_machine" if idx % 2 == 0 else "online",
            language=p_data["lang"],
            status=enc_status,
            has_red_flags=p_data.get("emergency", False),
            started_at=patient.created_at,
            completed_at=(patient.created_at + timedelta(seconds=duration_s)) if enc_status == "completed" else None,
            duration_seconds=duration_s if enc_status == "completed" else None,
        )
        db.add(encounter)
        db.flush()

        if p_data.get("emergency"):
            answers_list = [
                {"section": "chief_complaint", "question_id": "cc_main", "en": "Primary problem", "hi": "मुख्य समस्या", "val": p_data["emergency_kw"]},
                {"section": "chief_complaint", "question_id": "cc_duration", "en": "Duration", "hi": "अवधि", "val": "Less than 24 hours (Sudden/Acute)"},
                {"section": "chief_complaint", "question_id": "cc_severity", "en": "Severity", "hi": "गंभीरता", "val": "9"},
                {"section": "past_medical", "question_id": "pmh_conditions", "en": "Past conditions", "hi": "पिछली बीमारियां", "val": "Hypertension (High Blood Pressure)"},
                {"section": "medications_and_allergies", "question_id": "med_current", "en": "Medications", "hi": "वर्तमान दवाएं", "val": "Telmisartan 40mg daily"},
                {"section": "medications_and_allergies", "question_id": "allergy_known", "en": "Allergies", "hi": "एलर्जी", "val": "No known allergies"},
            ]
        elif p_data["scenario"] == "viral_fever":
            answers_list = [
                {"section": "chief_complaint", "question_id": "cc_main", "en": "Primary problem", "hi": "मुख्य समस्या", "val": "Fever & Chills (बुखार और ठंड लगना)"},
                {"section": "chief_complaint", "question_id": "cc_location", "en": "Location", "hi": "स्थान", "val": "Generalized body ache and frontal headache"},
                {"section": "chief_complaint", "question_id": "cc_duration", "en": "Duration", "hi": "अवधि", "val": "4 to 7 days"},
                {"section": "chief_complaint", "question_id": "cc_severity", "en": "Severity", "hi": "गंभीरता", "val": "6"},
                {"section": "medications_and_allergies", "question_id": "med_current", "en": "Medications", "hi": "वर्तमान दवाएं", "val": "Paracetamol 650mg SOS"},
                {"section": "medications_and_allergies", "question_id": "allergy_known", "en": "Allergies", "hi": "एलर्जी", "val": "No known allergies"},
            ]
        else:
            answers_list = [
                {"section": "chief_complaint", "question_id": "cc_main", "en": "Primary problem", "hi": "मुख्य समस्या", "val": "Stomach / Abdominal Pain"},
                {"section": "chief_complaint", "question_id": "cc_duration", "en": "Duration", "hi": "अवधि", "val": "1 to 3 days"},
                {"section": "chief_complaint", "question_id": "cc_severity", "en": "Severity", "hi": "गंभीरता", "val": "5"},
                {"section": "past_medical", "question_id": "pmh_conditions", "en": "Past conditions", "hi": "पिछली बीमारियां", "val": "Diabetes Mellitus"},
                {"section": "medications_and_allergies", "question_id": "med_current", "en": "Medications", "hi": "वर्तमान दवाएं", "val": "Metformin 500mg BD"},
                {"section": "medications_and_allergies", "question_id": "allergy_known", "en": "Allergies", "hi": "एलर्जी", "val": "Penicillin / Antibiotic allergy"},
            ]

        for a in answers_list:
            db.add(InterviewAnswer(
                encounter_id=encounter.id,
                section=a["section"],
                question_id=a["question_id"],
                question_text_en=a["en"],
                question_text_hi=a["hi"],
                answer_value=a["val"],
                input_method="touch_choice",
            ))
        db.flush()

        red_flag_eval = evaluate_answers_for_red_flags([
            {"question_id": a["question_id"], "answer_value": a["val"], "section": a["section"]}
            for a in answers_list
        ])
        if red_flag_eval.has_red_flags:
            encounter.has_red_flags = True
            encounter.red_flag_details = json.dumps([alert.model_dump() for alert in red_flag_eval.alerts])
            db.flush()

        doc_extractions = []
        if p_data.get("has_doc"):
            doc = MedicalDocument(
                encounter_id=encounter.id,
                patient_id=patient.id,
                original_filename=f"synthetic_{p_data['doc_type']}_{patient.patient_ref}.pdf",
                storage_filename=f"seed_{p_data['ref']}.pdf",
                file_type="application/pdf",
                file_size_bytes=104200,
                doc_type=p_data["doc_type"],
                ocr_status="completed",
                upload_timestamp=patient.created_at + timedelta(minutes=5),
            )
            db.add(doc)
            db.flush()

            ext = DocumentExtraction(
                document_id=doc.id,
                raw_extracted_text=p_data["doc_text"],
                edited_text=p_data["doc_text"],
                confidence=92.5,
                is_manually_edited=False,
                edited_by="system",
            )
            db.add(ext)
            db.flush()
            doc_extractions.append({
                "filename": doc.original_filename,
                "doc_type": doc.doc_type,
                "raw_text": ext.raw_extracted_text,
                "edited_text": ext.edited_text,
            })

        if enc_status == "completed":
            summary_schema = build_deterministic_demo_summary(
                patient_ref=patient.patient_ref,
                encounter_ref=encounter.encounter_ref,
                patient_age=patient.age,
                patient_gender=patient.gender,
                answers=[{"question_id": a["question_id"], "answer_value": a["val"], "section": a["section"]} for a in answers_list],
                documents_extractions=doc_extractions,
                red_flags=[alert.model_dump() for alert in red_flag_eval.alerts],
            )
            is_reviewed = p_data.get("status_reviewed", False)
            if is_reviewed:
                summary_schema.summary_status = "Reviewed"
            summary_json = summary_schema.model_dump_json()

            summary = ClinicalSummary(
                encounter_id=encounter.id,
                patient_ref=patient.patient_ref,
                encounter_ref=encounter.encounter_ref,
                status="reviewed" if is_reviewed else "draft",
                generation_source="deterministic_demo_fallback",
                structured_data=summary_json,
                clinician_notes="Checked and verified during demo consultation." if is_reviewed else None,
                reviewed_by=doc_profile.user.full_name if is_reviewed else None,
                reviewed_at=(encounter.completed_at + timedelta(minutes=20)) if is_reviewed else None,
                created_at=encounter.completed_at or now,
            )
            db.add(summary)
            db.flush()

            db.add(SummaryRevision(
                summary_id=summary.id,
                revision_number=1,
                previous_status="none",
                new_status="reviewed" if is_reviewed else "draft",
                change_summary="Initial synthetic demonstration intake summary",
                snapshot_data=summary_json,
                edited_by="system",
                created_at=summary.created_at,
            ))

        if p_data.get("has_rx"):
            is_issued = p_data.get("rx_issued", False)
            rx = Prescription(
                appointment_id=appointment.id,
                doctor_id=doc_profile.id,
                patient_id=patient.id,
                prescription_number=f"RX-2026-{idx + 1:06d}",
                status=PrescriptionStatus.ISSUED.value if is_issued else PrescriptionStatus.DRAFT.value,
                diagnosis="Acute viral febrile syndrome (Synthetic Demo)" if idx == 0 else "Bilateral knee osteoarthritis (Synthetic Demo)",
                notes="Maintain oral hydration and rest. Return immediately if red-flag symptoms occur.",
                follow_up_date=today + timedelta(days=5),
                issued_at=now if is_issued else None,
            )
            db.add(rx)
            db.flush()
            db.add(PrescriptionItem(
                prescription_id=rx.id,
                medicine_name="Tab Paracetamol 650mg",
                dosage="1 tablet",
                frequency="SOS for fever > 100°F (max 3/day)",
                duration="3 days",
                instructions="Take after light meal with water",
            ))

        db.add(AuditEvent(
            user_id=patient_user.id,
            encounter_id=encounter.id,
            patient_id=patient.id,
            event_type="encounter_completed" if enc_status == "completed" else "encounter_started",
            actor="patient",
            description=f"Synthetic patient intake {enc_status} for {patient.patient_ref}",
            timestamp=encounter.started_at,
        ))

    db.commit()
    print("Synthetic 4-role seed dataset populated successfully.")
    if generated_ephemeral:
        print(f"Local-dev ephemeral demo password for seeded demo accounts: {demo_password}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed MediCare Integrated database.")
    parser.add_argument("--catalogs-only", action="store_true", help="Seed specialties catalog only (no demo users).")
    parser.add_argument(
        "--seed-demo",
        action="store_true",
        help="Explicitly populate synthetic evaluation accounts using SEED_DEMO_PASSWORD env var.",
    )
    args = parser.parse_args()

    db = SessionLocal()
    try:
        seed_database(
            db,
            catalogs_only=args.catalogs_only,
            allow_explicit_demo_seed=args.seed_demo,
        )
    finally:
        db.close()
