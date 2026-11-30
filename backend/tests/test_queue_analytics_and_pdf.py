"""Phase 8 tests: public queue privacy, real analytics aggregations, template versioning, and Hindi PDF export."""

import io
import json

from fastapi.testclient import TestClient
from pypdf import PdfReader
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.auth import AuditEvent
from app.models.hospital import Department, DoctorProfile
from app.models.patient import Patient


def _login_bearer(client: TestClient, username: str, password: str) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/login",
        json={"identifier": username, "password": password},
    )
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['data']['access_token']}"}


def test_public_queue_display_omits_all_patient_pii_and_ids(
    client: TestClient,
    demo_credentials: dict[str, str],
    db_session: Session,
) -> None:
    pw = demo_credentials["password"]
    rec_headers = _login_bearer(client, "reception.demo", pw)
    doc_headers = _login_bearer(client, "dr.genmed", pw)

    gen_med = db_session.scalar(select(Department).where(Department.code == "GEN_MED"))
    doctor = db_session.scalar(select(DoctorProfile).where(DoctorProfile.department_id == gen_med.id))
    patient = db_session.scalar(select(Patient).where(Patient.uhid == "MC-SYN-2026-0001"))
    assert gen_med is not None and doctor is not None and patient is not None

    walkin = client.post(
        "/api/v1/encounters/walk-in",
        json={
            "patient_id": patient.id,
            "department_id": gen_med.id,
            "doctor_id": doctor.id,
            "selected_language": "hi",
        },
        headers=rec_headers,
    )
    assert walkin.status_code == 201
    enc_id = walkin.json()["data"]["encounter"]["id"]
    token_disp = walkin.json()["data"]["encounter"]["token_display"]

    # Public queue accessible without login
    q1 = client.get("/api/v1/public/queue-display")
    assert q1.status_code == 200
    body_str = json.dumps(q1.json(), ensure_ascii=False)
    assert token_disp in body_str
    assert "Waiting" in body_str

    # Must NEVER expose patient name, UHID, phone, or internal patient/encounter IDs
    assert "Ramesh Kumar" not in body_str
    assert "MC-SYN-2026-0001" not in body_str
    assert "9000000101" not in body_str
    entry = q1.json()["data"]["entries"][0]
    assert set(entry.keys()) == {
        "department_code",
        "department_name",
        "department_name_hi",
        "token_display",
        "doctor_name",
        "room_number",
        "display_status",
    }

    # Call patient -> public status flips to Called
    assert client.post(f"/api/v1/doctor/encounters/{enc_id}/call", headers=doc_headers).status_code == 200
    q2 = client.get("/api/v1/public/queue-display")
    assert q2.json()["data"]["entries"][0]["display_status"] == "Called"


def test_analytics_overview_real_db_aggregations_and_filters(
    client: TestClient,
    demo_credentials: dict[str, str],
    db_session: Session,
) -> None:
    pw = demo_credentials["password"]
    rec_headers = _login_bearer(client, "reception.demo", pw)
    admin_headers = _login_bearer(client, "admin.demo", pw)

    # Receptionist cannot read analytics
    assert client.get("/api/v1/analytics/overview", headers=rec_headers).status_code == 403

    gen_med = db_session.scalar(select(Department).where(Department.code == "GEN_MED"))
    ent = db_session.scalar(select(Department).where(Department.code == "ENT"))
    patient = db_session.scalar(select(Patient).order_by(Patient.id.asc()))
    assert gen_med is not None and ent is not None and patient is not None

    # Add one ENT Hindi walk-in and complete intake
    walkin = client.post(
        "/api/v1/encounters/walk-in",
        json={"patient_id": patient.id, "department_id": ent.id, "selected_language": "hi"},
        headers=rec_headers,
    ).json()["data"]
    enc_id = walkin["encounter"]["id"]
    vc = walkin["visit_code_details"]["visit_code"]
    pt_token = client.post("/api/v1/kiosk/redeem", json={"visit_code": vc}).json()["data"]["patient_token"]
    pt_headers = {"Authorization": f"Bearer {pt_token}"}
    client.post(f"/api/v1/intake/encounters/{enc_id}/consent", json={"accepted": True, "language": "hi"}, headers=pt_headers)
    client.put(
        f"/api/v1/intake/encounters/{enc_id}/answers",
        json={
            "answers": [
                {"section": "present_illness", "question_key": "chief_complaint", "question_label_snapshot": "मुख्य समस्या", "answer_state": "reported_present", "original_text": "कान दर्द", "language": "hi"},
                {"section": "present_illness", "question_key": "onset", "question_label_snapshot": "शुरुआत", "answer_state": "reported_present", "answer_value_json": {"choice": "sudden"}, "language": "hi"},
                {"section": "present_illness", "question_key": "duration", "question_label_snapshot": "अवधि", "answer_state": "reported_present", "original_text": "2 दिन", "language": "hi"},
            ]
        },
        headers=pt_headers,
    )
    client.post(f"/api/v1/intake/encounters/{enc_id}/submit", headers=pt_headers)

    # All-departments overview includes historical seeded + new ENT encounter
    all_resp = client.get("/api/v1/analytics/overview", headers=admin_headers)
    assert all_resp.status_code == 200
    data = all_resp.json()["data"]
    assert data["total_synthetic_patients"] == 4
    assert data["total_encounters"] == 2
    assert data["walk_in_encounters_count"] == 2
    assert data["completed_interviews_count"] == 2
    assert data["language_usage"]["hi"] == 2
    assert data["average_interview_completion_minutes"] is not None

    # Filtering by ENT department narrows sample size to 1
    ent_resp = client.get(f"/api/v1/analytics/overview?department_id={ent.id}", headers=admin_headers)
    assert ent_resp.status_code == 200
    assert ent_resp.json()["data"]["sample_size_encounters"] == 1


def test_hindi_devanagari_pdf_export_shaping_and_draft_vs_signed_status(
    client: TestClient,
    demo_credentials: dict[str, str],
    db_session: Session,
) -> None:
    pw = demo_credentials["password"]
    rec_headers = _login_bearer(client, "reception.demo", pw)
    nurse_headers = _login_bearer(client, "nurse.demo", pw)
    doc_headers = _login_bearer(client, "dr.genmed", pw)
    admin_headers = _login_bearer(client, "admin.demo", pw)

    gen_med = db_session.scalar(select(Department).where(Department.code == "GEN_MED"))
    patient = db_session.scalar(select(Patient).where(Patient.uhid == "MC-SYN-2026-0001"))
    assert gen_med is not None and patient is not None

    walkin = client.post(
        "/api/v1/encounters/walk-in",
        json={"patient_id": patient.id, "department_id": gen_med.id, "selected_language": "hi"},
        headers=rec_headers,
    ).json()["data"]
    enc_id = walkin["encounter"]["id"]
    vc = walkin["visit_code_details"]["visit_code"]
    pt_token = client.post("/api/v1/kiosk/redeem", json={"visit_code": vc}).json()["data"]["patient_token"]
    pt_headers = {"Authorization": f"Bearer {pt_token}"}

    # Mixed Hindi-English text with matras, conjuncts (क्ष, त्र, ज्ञ, प्र, स्वस्थ), and long paragraph
    hindi_paragraph = (
        "मरीज को पिछले 3 दिनों से तेज बुखार (Fever 39.6°C), खांसी और सांस लेने में कठिनाई हो रही है। "
        "परीक्षण शब्द: कि की कु कृ के कै को कौ तथा संयुक्ताक्षर क्ष त्र ज्ञ प्र स्वस्थ स्वास्थ्य। "
        "यह एक लंबा पैराग्राफ है ताकि मल्टी-लाइन देवनागरी टेक्स्ट रैपिंग और टेबल सेल्स की जांच हो सके।"
    )
    client.post(f"/api/v1/intake/encounters/{enc_id}/consent", json={"accepted": True, "language": "hi"}, headers=pt_headers)
    client.put(
        f"/api/v1/intake/encounters/{enc_id}/answers",
        json={
            "answers": [
                {"section": "present_illness", "question_key": "chief_complaint", "question_label_snapshot": "मुख्य समस्या", "answer_state": "reported_present", "original_text": hindi_paragraph, "language": "hi"},
                {"section": "present_illness", "question_key": "onset", "question_label_snapshot": "शुरुआत", "answer_state": "reported_present", "answer_value_json": {"choice": "sudden"}, "language": "hi"},
                {"section": "present_illness", "question_key": "duration", "question_label_snapshot": "अवधि", "answer_state": "reported_present", "original_text": "3 दिन", "language": "hi"},
            ]
        },
        headers=pt_headers,
    )
    client.post(f"/api/v1/intake/encounters/{enc_id}/submit", headers=pt_headers)

    client.post(
        f"/api/v1/triage/encounters/{enc_id}/vitals",
        json={"systolic_bp": 134, "diastolic_bp": 86, "pulse_bpm": 96, "temperature_c": 39.6, "spo2_percent": 91},
        headers=nurse_headers,
    )
    client.post(f"/api/v1/doctor/encounters/{enc_id}/ai-draft", json={}, headers=doc_headers)

    # Unsigned export must clearly label UNREVIEWED DRAFT
    draft_pdf_resp = client.get(f"/api/v1/doctor/encounters/{enc_id}/export-pdf", headers=doc_headers)
    assert draft_pdf_resp.status_code == 200
    assert draft_pdf_resp.headers["content-type"] == "application/pdf"
    assert draft_pdf_resp.content.startswith(b"%PDF-")
    reader1 = PdfReader(io.BytesIO(draft_pdf_resp.content))
    extracted1 = "\n".join(page.extract_text() or "" for page in reader1.pages)
    assert "UNREVIEWED DRAFT" in extracted1
    assert "MC-SYN-2026-0001" in extracted1

    # Sign clinical note and re-export -> DOCTOR-REVIEWED & SIGNED
    note_id = client.post(
        f"/api/v1/doctor/encounters/{enc_id}/notes",
        json={
            "chief_complaint": "बुखार एवं खांसी",
            "clinical_impression": "Acute febrile respiratory symptoms — clinical assessment recorded.",
            "advice_and_plan": "Hydration and monitoring.",
            "status": "draft",
        },
        headers=doc_headers,
    ).json()["data"]["id"]
    client.post(f"/api/v1/doctor/encounters/{enc_id}/notes/{note_id}/sign", headers=doc_headers)

    signed_pdf_resp = client.get(f"/api/v1/doctor/encounters/{enc_id}/export-pdf", headers=doc_headers)
    assert signed_pdf_resp.status_code == 200
    reader2 = PdfReader(io.BytesIO(signed_pdf_resp.content))
    extracted2 = "\n".join(page.extract_text() or "" for page in reader2.pages)
    assert "DOCTOR-REVIEWED & SIGNED" in extracted2

    assert db_session.scalar(select(AuditEvent).where(AuditEvent.event_type == "encounter_pdf_exported")) is not None

    # Admin intake template listing and versioning
    tmpls = client.get("/api/v1/admin/templates", headers=admin_headers)
    assert tmpls.status_code == 200
    first_tmpl = tmpls.json()["data"][0]
    new_ver = client.post(
        f"/api/v1/admin/templates/{first_tmpl['id']}/versions",
        json={"schema_json": first_tmpl["latest_version"]["schema_json"], "is_published": True},
        headers=admin_headers,
    )
    assert new_ver.status_code == 201
    assert new_ver.json()["data"]["version_number"] == 2
