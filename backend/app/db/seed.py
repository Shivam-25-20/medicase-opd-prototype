"""Idempotent database seeding for reference catalogs and synthetic academic demo data."""

import argparse
from datetime import date, datetime, time, timedelta, timezone
import os
import secrets
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_secret
from app.db.session import SessionLocal
from app.db.seed_data import (
    ALLERGEN_CATALOG_SEED,
    COMMON_HISTORY_QUESTIONS,
    DEFAULT_APP_SETTINGS_SEED,
    DEPARTMENT_TEMPLATES_SEED,
    DEPARTMENTS_SEED,
    MEDICINE_MAPPINGS_SEED,
    REVIEW_OF_SYSTEMS_QUESTIONS,
    ROLES_SEED,
)
from app.models.clinical import AllergenCatalog, Allergy, EncounterVital, MedicineIngredientMapping
from app.models.hospital import AppSetting, Department, DoctorProfile, DoctorSchedule
from app.models.intake import IntakeTemplate, IntakeTemplateVersion
from app.models.kiosk import KioskDevice
from app.models.patient import Encounter, EncounterStatusHistory, OpdTokenSequence, Patient
from app.models.auth import Role, User


def normalize_text(value: str) -> str:
    """Normalize names and medicine strings for consistent matching."""
    return " ".join(value.strip().lower().split())


def normalize_phone(phone: str | None) -> str | None:
    """Strip non-digit characters from phone numbers for matching."""
    if not phone:
        return None
    digits = "".join(ch for ch in phone if ch.isdigit())
    return digits[-10:] if len(digits) >= 10 else digits or None


def seed_reference_catalogs(db: Session) -> dict[str, Any]:
    """Seed roles, departments, intake templates, allergen catalog, mappings, and settings."""
    roles_by_name: dict[str, Role] = {}
    for item in ROLES_SEED:
        role = db.scalar(select(Role).where(Role.name == item["name"]))
        if role is None:
            role = Role(name=item["name"], description=item["description"])
            db.add(role)
            db.flush()
        roles_by_name[role.name] = role

    departments_by_code: dict[str, Department] = {}
    for item in DEPARTMENTS_SEED:
        dept = db.scalar(select(Department).where(Department.code == item["code"]))
        if dept is None:
            dept = Department(**item)
            db.add(dept)
            db.flush()
        departments_by_code[dept.code] = dept

    for dept_code, tmpl_cfg in DEPARTMENT_TEMPLATES_SEED.items():
        dept = departments_by_code[dept_code]
        template = db.scalar(select(IntakeTemplate).where(IntakeTemplate.code == tmpl_cfg["code"]))
        if template is None:
            template = IntakeTemplate(
                department_id=dept.id,
                code=tmpl_cfg["code"],
                name=tmpl_cfg["name"],
                name_hi=tmpl_cfg["name_hi"],
                is_active=True,
            )
            db.add(template)
            db.flush()

        latest_ver = db.scalar(
            select(IntakeTemplateVersion)
            .where(IntakeTemplateVersion.template_id == template.id)
            .order_by(IntakeTemplateVersion.version_number.desc())
        )
        expected_common_count = len(COMMON_HISTORY_QUESTIONS)
        expected_dept_count = len(tmpl_cfg["specific_questions"])
        needs_new_version = latest_ver is None or (
            isinstance(latest_ver.schema_json, dict)
            and (
                len(latest_ver.schema_json.get("common_questions", [])) < expected_common_count
                or len(latest_ver.schema_json.get("department_questions", [])) < expected_dept_count
            )
        )
        if needs_new_version:
            next_ver_num = (latest_ver.version_number + 1) if latest_ver else 1
            schema_json = {
                "department_code": dept_code,
                "version": next_ver_num,
                "common_questions": COMMON_HISTORY_QUESTIONS,
                "department_questions": tmpl_cfg["specific_questions"],
                "review_of_systems": REVIEW_OF_SYSTEMS_QUESTIONS,
            }
            db.add(
                IntakeTemplateVersion(
                    template_id=template.id,
                    version_number=next_ver_num,
                    schema_json=schema_json,
                    is_published=True,
                )
            )

    allergens_by_code: dict[str, AllergenCatalog] = {}
    for item in ALLERGEN_CATALOG_SEED:
        allergen = db.scalar(select(AllergenCatalog).where(AllergenCatalog.code == item["code"]))
        if allergen is None:
            allergen = AllergenCatalog(**item)
            db.add(allergen)
            db.flush()
        allergens_by_code[allergen.code] = allergen

    for item in MEDICINE_MAPPINGS_SEED:
        norm_med = normalize_text(str(item["medicine_name"]))
        existing_map = db.scalar(
            select(MedicineIngredientMapping).where(
                MedicineIngredientMapping.normalized_medicine_name == norm_med
            )
        )
        if existing_map is None:
            allergen_code = item["allergen_code"]
            allergen_id = allergens_by_code[allergen_code].id if allergen_code else None
            db.add(
                MedicineIngredientMapping(
                    medicine_name=str(item["medicine_name"]),
                    normalized_medicine_name=norm_med,
                    generic_ingredient=str(item["generic_ingredient"]),
                    allergen_catalog_id=allergen_id,
                    allergen_group=item["allergen_group"],
                    notes=item["notes"],
                )
            )

    for setting_item in DEFAULT_APP_SETTINGS_SEED:
        existing_setting = db.scalar(select(AppSetting).where(AppSetting.key == setting_item["key"]))
        if existing_setting is None:
            db.add(AppSetting(**setting_item))

    db.flush()
    return {"roles": roles_by_name, "departments": departments_by_code, "allergens": allergens_by_code}


def seed_synthetic_demo_data(
    db: Session,
    *,
    demo_password: str | None = None,
    staff_pin: str | None = None,
) -> dict[str, Any]:
    """Seed synthetic staff, kiosk devices, and synthetic patients ONLY for dev/testing."""
    settings = get_settings()
    if settings.APP_ENV == "production":
        raise RuntimeError("Refusing to seed demo accounts or synthetic fixtures in production environment.")

    refs = seed_reference_catalogs(db)
    roles: dict[str, Role] = refs["roles"]
    departments: dict[str, Department] = refs["departments"]
    allergens: dict[str, AllergenCatalog] = refs["allergens"]

    generated_creds: list[dict[str, str]] = []
    chosen_pin = staff_pin or str(100000 + secrets.randbelow(900000))

    staff_specs = [
        ("admin.demo", "admin.demo@medicase.example", "Dr. Kavita Deshmukh (Demo Admin)", "admin", None),
        ("reception.demo", "reception.demo@medicase.example", "Neha Gupta (Demo Reception)", "receptionist", None),
        ("nurse.demo", "nurse.demo@medicase.example", "Suman Verma (Demo Triage Nurse)", "triage_nurse", None),
        ("dr.genmed", "dr.genmed@medicase.example", "Dr. Aarav Sharma", "doctor", ("GEN_MED", "MD General Medicine", "OPD-101")),
        ("dr.ent", "dr.ent@medicase.example", "Dr. Meera Nair", "doctor", ("ENT", "MS ENT", "OPD-104")),
        ("dr.ortho", "dr.ortho@medicase.example", "Dr. Rohan Kulkarni", "doctor", ("ORTHO", "MS Orthopedics", "OPD-108")),
        ("dr.derm", "dr.derm@medicase.example", "Dr. Priya Verma", "doctor", ("DERM", "MD Dermatology", "OPD-112")),
        ("dr.peds", "dr.peds@medicase.example", "Dr. Kabir Sen", "doctor", ("PEDS", "MD Pediatrics", "OPD-115")),
    ]

    users_by_username: dict[str, User] = {}
    doctors_by_dept: dict[str, DoctorProfile] = {}

    for username, email, full_name, role_name, doc_meta in staff_specs:
        user = db.scalar(select(User).where(User.username == username))
        if user is None:
            pw = demo_password or secrets.token_urlsafe(10)
            user = User(
                username=username,
                email=email,
                full_name=full_name,
                password_hash=hash_secret(pw),
                staff_pin_hash=hash_secret(chosen_pin),
                role_id=roles[role_name].id,
                is_active=True,
            )
            db.add(user)
            db.flush()
            generated_creds.append({"username": username, "role": role_name, "password": pw, "staff_pin": chosen_pin})
        users_by_username[username] = user

        if doc_meta is not None:
            dept_code, qual, room = doc_meta
            doc_profile = db.scalar(select(DoctorProfile).where(DoctorProfile.user_id == user.id))
            if doc_profile is None:
                doc_profile = DoctorProfile(
                    user_id=user.id,
                    department_id=departments[dept_code].id,
                    registration_number=f"SYN-MCI-{1000 + user.id}",
                    qualification=qual,
                    consultation_room=room,
                    slot_duration_minutes=15,
                    is_available=True,
                )
                db.add(doc_profile)
                db.flush()
                for dow in range(0, 6):
                    db.add(
                        DoctorSchedule(
                            doctor_id=doc_profile.id,
                            day_of_week=dow,
                            start_time=time(9, 0),
                            end_time=time(13, 30),
                            is_active=True,
                        )
                    )
            doctors_by_dept[dept_code] = doc_profile

    kiosk_specs = [
        ("KIOSK-OPD-01", "Main OPD Lobby Kiosk 1", "Ground Floor Waiting Hall", None),
        ("KIOSK-OPD-02", "General Medicine Corridor Kiosk", "First Floor OPD Wing", departments["GEN_MED"].id),
    ]
    kiosk_tokens: list[dict[str, str]] = []
    for dev_code, name, loc, dept_id in kiosk_specs:
        kiosk = db.scalar(select(KioskDevice).where(KioskDevice.device_code == dev_code))
        if kiosk is None:
            raw_token = secrets.token_urlsafe(24)
            kiosk = KioskDevice(
                device_code=dev_code,
                name=name,
                location=loc,
                department_id=dept_id,
                device_token_hash=hash_secret(raw_token),
                is_active=True,
            )
            db.add(kiosk)
            kiosk_tokens.append({"device_code": dev_code, "device_token": raw_token})

    synthetic_patients_specs = [
        {
            "uhid": "MC-SYN-2026-0001",
            "full_name": "Ramesh Kumar (Synthetic)",
            "date_of_birth": date(1972, 5, 14),
            "age_years": 54,
            "sex": "male",
            "phone": "9000000101",
            "address": "Sector 4 Synthetic Colony, Demo City",
            "preferred_language": "hi",
            "emergency_contact_name": "Kamla Devi (Synthetic)",
            "emergency_contact_phone": "9000000201",
            "allergy": ("ALLERGEN_PENICILLIN", "Penicillin", "Skin rash and itching", "moderate"),
        },
        {
            "uhid": "MC-SYN-2026-0002",
            "full_name": "Sunita Devi (Synthetic)",
            "date_of_birth": date(1984, 9, 22),
            "age_years": 42,
            "sex": "female",
            "phone": "9000000102",
            "address": "Lane 8 Synthetic Nagar, Demo City",
            "preferred_language": "hi",
            "emergency_contact_name": "Rajesh Prasad (Synthetic)",
            "emergency_contact_phone": "9000000202",
            "allergy": ("ALLERGEN_SULFA", "Sulfa drugs", "Hives reported by patient", "moderate"),
        },
        {
            "uhid": "MC-SYN-2026-0003",
            "full_name": "Ananya Rao (Synthetic)",
            "date_of_birth": date(1998, 2, 10),
            "age_years": 28,
            "sex": "female",
            "phone": "9000000103",
            "address": "Block C Synthetic Enclave, Demo City",
            "preferred_language": "en",
            "emergency_contact_name": "Vikram Rao (Synthetic)",
            "emergency_contact_phone": "9000000203",
            "allergy": ("ALLERGEN_NSAID", "Ibuprofen / NSAIDs", "Gastric distress and facial swelling", "severe"),
        },
        {
            "uhid": "MC-SYN-2026-0004",
            "full_name": "Vivaan Joshi (Synthetic)",
            "date_of_birth": date(2019, 11, 3),
            "age_years": 7,
            "sex": "male",
            "phone": "9000000104",
            "address": "Park Road Synthetic Apartments, Demo City",
            "preferred_language": "en",
            "emergency_contact_name": "Kavita Joshi (Synthetic)",
            "emergency_contact_phone": "9000000204",
            "allergy": None,
        },
    ]

    seeded_patients: dict[str, Patient] = {}
    reception_user = users_by_username["reception.demo"]
    nurse_user = users_by_username["nurse.demo"]

    for p_spec in synthetic_patients_specs:
        patient = db.scalar(select(Patient).where(Patient.uhid == p_spec["uhid"]))
        if patient is None:
            allergy_info = p_spec["allergy"]
            patient = Patient(
                uhid=p_spec["uhid"],
                full_name=p_spec["full_name"],
                normalized_name=normalize_text(p_spec["full_name"]),
                date_of_birth=p_spec["date_of_birth"],
                age_years=p_spec["age_years"],
                sex=p_spec["sex"],
                phone=p_spec["phone"],
                normalized_phone=normalize_phone(p_spec["phone"]),
                address=p_spec["address"],
                preferred_language=p_spec["preferred_language"],
                emergency_contact_name=p_spec["emergency_contact_name"],
                emergency_contact_phone=p_spec["emergency_contact_phone"],
                is_synthetic=True,
                created_by_user_id=reception_user.id,
            )
            db.add(patient)
            db.flush()

            if allergy_info is not None:
                a_code, a_name, reaction, sev = allergy_info
                db.add(
                    Allergy(
                        patient_id=patient.id,
                        allergen_catalog_id=allergens[a_code].id,
                        allergen_name=a_name,
                        reaction=reaction,
                        severity=sev,
                        source="patient_reported",
                        is_active=True,
                        recorded_by_user_id=reception_user.id,
                    )
                )
        seeded_patients[patient.uhid] = patient

    # Seed one historical completed encounter for Ramesh Kumar (Synthetic) to support follow-up comparison demos.
    hist_enc_code = "ENC-SYN-HIST-0001"
    if db.scalar(select(Encounter).where(Encounter.encounter_code == hist_enc_code)) is None:
        past_date = date.today() - timedelta(days=14)
        past_ts = datetime.now(timezone.utc) - timedelta(days=14)
        gen_med = departments["GEN_MED"]
        seq = db.scalar(
            select(OpdTokenSequence).where(
                OpdTokenSequence.department_id == gen_med.id,
                OpdTokenSequence.service_date == past_date,
            )
        )
        if seq is None:
            seq = OpdTokenSequence(department_id=gen_med.id, service_date=past_date, last_token_number=1)
            db.add(seq)
            db.flush()

        hist_enc = Encounter(
            encounter_code=hist_enc_code,
            patient_id=seeded_patients["MC-SYN-2026-0001"].id,
            department_id=gen_med.id,
            doctor_id=doctors_by_dept["GEN_MED"].id,
            encounter_type="walk_in",
            service_date=past_date,
            token_number=1,
            token_display="GM-001",
            status="completed",
            selected_language="hi",
            intake_started_at=past_ts,
            intake_completed_at=past_ts + timedelta(minutes=6),
            called_at=past_ts + timedelta(minutes=20),
            completed_at=past_ts + timedelta(minutes=35),
            created_by_user_id=reception_user.id,
        )
        db.add(hist_enc)
        db.flush()

        db.add(
            EncounterVital(
                encounter_id=hist_enc.id,
                systolic_bp=148,
                diastolic_bp=92,
                pulse_bpm=92,
                respiratory_rate=18,
                temperature_c=37.4,
                spo2_percent=97,
                height_cm=169.0,
                weight_kg=74.5,
                nurse_observations="Synthetic historical baseline visit for follow-up vital comparison.",
                source="staff_triage",
                measured_at=past_ts + timedelta(minutes=12),
                recorded_by_user_id=nurse_user.id,
            )
        )
        db.add(
            EncounterStatusHistory(
                encounter_id=hist_enc.id,
                from_status=None,
                to_status="completed",
                to_department_id=gen_med.id,
                action="seed_historical_encounter",
                notes="Synthetic prior encounter for follow-up comparison demonstration.",
                actor_user_id=reception_user.id,
                created_at=past_ts,
            )
        )

    db.commit()
    return {
        "generated_staff_credentials": generated_creds,
        "generated_kiosk_tokens": kiosk_tokens,
        "synthetic_patients_count": len(seeded_patients),
    }


def main() -> None:
    """CLI entrypoint for seeding catalogs and optional development demo data."""
    parser = argparse.ArgumentParser(description="Seed MediCase catalogs and synthetic demo data.")
    parser.add_argument(
        "--catalogs-only",
        action="store_true",
        help="Seed only reference catalogs (safe for all environments; creates no user accounts).",
    )
    parser.add_argument(
        "--demo-password",
        default=os.environ.get("SEED_DEMO_PASSWORD"),
        help="Optional local-dev password for newly seeded demo staff accounts.",
    )
    args = parser.parse_args()

    with SessionLocal() as db:
        if args.catalogs_only:
            seed_reference_catalogs(db)
            db.commit()
            print("Reference catalogs seeded successfully (no accounts or synthetic patients created).")
        else:
            result = seed_synthetic_demo_data(db, demo_password=args.demo_password)
            print("Reference catalogs and synthetic academic demo data seeded successfully.")
            if result["generated_staff_credentials"]:
                print("\nGenerated local-dev demo staff credentials (printed once, not stored in plaintext):")
                for cred in result["generated_staff_credentials"]:
                    print(
                        f"  role={cred['role']:<13} username={cred['username']:<16} "
                        f"password={cred['password']}  staff_pin={cred['staff_pin']}"
                    )
            if result["generated_kiosk_tokens"]:
                print("\nGenerated local-dev kiosk device tokens (printed once):")
                for k in result["generated_kiosk_tokens"]:
                    print(f"  device={k['device_code']} token={k['device_token']}")


if __name__ == "__main__":
    main()
