"""Phase 2 foundation tests: config, migrations, models, seeding, health, and catalog APIs."""

import json
from pathlib import Path
import secrets

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import PLACEHOLDER_SECRET, Settings
from app.core.security import (
    generate_opaque_token,
    generate_visit_code,
    hash_secret,
    hash_token_sha256,
    verify_secret,
)
from app.db.seed import seed_reference_catalogs, seed_synthetic_demo_data
from app.db.session import build_engine
from app.models.hospital import Department
from app.models.intake import IntakeTemplateVersion
from app.models.patient import Encounter, Patient


EXPECTED_TABLES = {
    "roles",
    "users",
    "user_sessions",
    "audit_events",
    "departments",
    "doctor_profiles",
    "doctor_schedules",
    "app_settings",
    "patients",
    "appointments",
    "opd_token_sequences",
    "encounters",
    "encounter_status_history",
    "kiosk_devices",
    "visit_checkin_codes",
    "consents",
    "intake_templates",
    "intake_template_versions",
    "interview_answers",
    "encounter_vitals",
    "red_flag_events",
    "allergen_catalog",
    "medicine_ingredient_mappings",
    "allergies",
    "encounter_ai_drafts",
    "clinical_notes",
    "prescriptions",
    "medical_documents",
    "document_extractions",
}


def test_production_settings_reject_placeholder_secret_and_insecure_cookie() -> None:
    with pytest.raises(ValueError):
        Settings(
            APP_ENV="production",
            SECRET_KEY=PLACEHOLDER_SECRET,
            COOKIE_SECURE=True,
        )

    with pytest.raises(ValueError):
        Settings(
            APP_ENV="production",
            SECRET_KEY=secrets.token_hex(32),
            COOKIE_SECURE=False,
        )

    with pytest.raises(ValueError):
        Settings(
            APP_ENV="development",
            COOKIE_SAMESITE="none",
            COOKIE_SECURE=False,
        )


def test_cors_rejects_wildcard_with_credentials() -> None:
    with pytest.raises(ValueError):
        Settings(CORS_ORIGINS="*")


def test_database_url_normalizes_postgres_schemes() -> None:
    cfg = Settings(DATABASE_URL="postgres://user:pass@localhost:5432/medicase")
    assert cfg.DATABASE_URL.startswith("postgresql+psycopg://")


def test_security_hashing_and_token_generation() -> None:
    raw_pw = secrets.token_urlsafe(12)
    pw_hash = hash_secret(raw_pw)
    assert pw_hash != raw_pw
    assert verify_secret(raw_pw, pw_hash) is True
    assert verify_secret("wrong-password", pw_hash) is False

    opaque = generate_opaque_token()
    assert len(opaque) >= 32
    digest = hash_token_sha256(opaque, pepper="unit-test-pepper")
    assert digest != opaque
    assert len(digest) == 64

    code = generate_visit_code()
    assert len(code) == 9 and code[4] == "-"
    for ambiguous in ("0", "O", "1", "I"):
        assert ambiguous not in code


def test_alembic_migrations_create_all_tables(tmp_path: Path) -> None:
    db_path = tmp_path / "alembic_check.db"
    backend_dir = Path(__file__).resolve().parents[1]
    alembic_cfg = Config(str(backend_dir / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    alembic_cfg.set_main_option("sqlalchemy.url", f"sqlite:///{db_path.as_posix()}")

    command.upgrade(alembic_cfg, "head")

    engine = build_engine(f"sqlite:///{db_path.as_posix()}")
    inspector = inspect(engine)
    actual_tables = set(inspector.get_table_names())
    missing = EXPECTED_TABLES - actual_tables
    engine.dispose()
    assert not missing, f"Missing migrated tables: {missing}"


def test_sqlite_foreign_keys_are_enforced(db_session: Session) -> None:
    invalid_patient = Patient(
        uhid="MC-INVALID-FK-01",
        full_name="Invalid FK Synthetic",
        normalized_name="invalid fk synthetic",
        created_by_user_id=999999,
    )
    db_session.add(invalid_patient)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_seed_is_idempotent_and_general_hospital_only(db_session: Session) -> None:
    first = seed_synthetic_demo_data(db_session, demo_password=secrets.token_urlsafe(10), staff_pin="123456")
    assert first["synthetic_patients_count"] == 4
    assert len(first["generated_staff_credentials"]) == 8

    second = seed_synthetic_demo_data(db_session, demo_password=secrets.token_urlsafe(10), staff_pin="123456")
    assert second["generated_staff_credentials"] == []
    assert second["synthetic_patients_count"] == 4

    depts = db_session.scalars(select(Department)).all()
    assert {d.code for d in depts} == {"GEN_MED", "ENT", "ORTHO", "DERM", "PEDS"}

    # Confirm zero Ayurvedic terminology exists in seeded templates or departments
    forbidden_terms = ("prakriti", "vikriti", "dosha", "agni", "koshta", "ayurved")
    versions = db_session.scalars(select(IntakeTemplateVersion)).all()
    serialized = json.dumps([v.schema_json for v in versions], ensure_ascii=False).lower()
    for term in forbidden_terms:
        assert term not in serialized

    hist_enc = db_session.scalar(select(Encounter).where(Encounter.encounter_code == "ENC-SYN-HIST-0001"))
    assert hist_enc is not None
    assert hist_enc.status == "completed"


def test_seed_catalogs_only_creates_no_users(db_session: Session) -> None:
    seed_reference_catalogs(db_session)
    db_session.commit()
    patients = db_session.scalars(select(Patient)).all()
    assert patients == []


def test_health_endpoints(client: TestClient) -> None:
    for path in ("/health", "/api/v1/health"):
        resp = client.get(path)
        assert resp.status_code == 200
        assert resp.headers.get("X-Content-Type-Options") == "nosniff"
        assert resp.headers.get("X-Frame-Options") == "DENY"
        assert resp.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
        body = resp.json()
        assert body["success"] is True
        assert body["data"]["status"] == "healthy"
        assert body["data"]["database_connected"] is True
        assert body["data"]["ai_mode"] == "deterministic_demo_fallback"
        assert "Educational prototype only" in body["data"]["academic_disclaimer"]


def test_production_disables_openapi_docs(test_settings: Settings) -> None:
    from app.main import create_app

    prod_settings = Settings(
        APP_ENV="production",
        DATABASE_URL=test_settings.DATABASE_URL,
        SECRET_KEY=secrets.token_hex(32),
        COOKIE_SECURE=True,
        COOKIE_SAMESITE="none",
    )
    prod_app = create_app(settings_override=prod_settings)
    with TestClient(prod_app) as prod_client:
        assert prod_client.get("/docs").status_code == 404
        assert prod_client.get("/openapi.json").status_code == 404


def test_departments_and_bilingual_templates_endpoints(client: TestClient) -> None:
    dept_resp = client.get("/api/v1/departments")
    assert dept_resp.status_code == 200
    depts = dept_resp.json()["data"]
    assert len(depts) == 5
    codes = {d["code"] for d in depts}
    assert codes == {"GEN_MED", "ENT", "ORTHO", "DERM", "PEDS"}

    for code in codes:
        tmpl_resp = client.get(f"/api/v1/departments/{code}/template")
        assert tmpl_resp.status_code == 200
        tmpl_data = tmpl_resp.json()["data"]
        assert tmpl_data["latest_version"]["version_number"] == 1
        schema = tmpl_data["latest_version"]["schema_json"]
        assert len(schema["common_questions"]) >= 10
        assert len(schema["department_questions"]) >= 2
        assert len(schema["review_of_systems"]) == 8

    missing_resp = client.get("/api/v1/departments/UNKNOWN/template")
    assert missing_resp.status_code == 404
    err = missing_resp.json()
    assert err["success"] is False
    assert err["error"]["code"] == "HTTP_404"


def test_integrations_status_honestly_reports_not_connected(client: TestClient) -> None:
    resp = client.get("/api/v1/integrations/status")
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert "Not Connected" in data["disclaimer"]
    items = {item["key"]: item for item in data["items"]}
    assert items["abha_auth"]["status"] == "Not Connected"
    assert items["abdm_consent"]["status"] == "Not Connected"
    assert items["abdm_records"]["status"] == "Not Connected"
    assert items["hospital_his"]["status"] == "Not Connected"
    assert items["fhir_exchange"]["status"] == "Not Implemented"
    assert items["production_security_review"]["status"] == "Not Completed"
