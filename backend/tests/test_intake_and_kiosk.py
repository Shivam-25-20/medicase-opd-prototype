"""Phase 4 tests: consent enforcement, bilingual interview persistence, emergency rules, and isolation."""

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.models.clinical import Allergy, RedFlagEvent
from app.models.hospital import Department
from app.models.intake import InterviewAnswer
from app.models.patient import Encounter, Patient


def _login_bearer(client: TestClient, username: str, password: str) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/login",
        json={"identifier": username, "password": password},
    )
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['data']['access_token']}"}


def _create_walkin_and_redeem(
    client: TestClient,
    rec_headers: dict[str, str],
    patient_id: int,
    department_id: int,
    language: str = "hi",
) -> tuple[int, dict[str, str]]:
    walkin = client.post(
        "/api/v1/encounters/walk-in",
        json={"patient_id": patient_id, "department_id": department_id, "selected_language": language},
        headers=rec_headers,
    )
    assert walkin.status_code == 201
    enc_id = walkin.json()["data"]["encounter"]["id"]
    visit_code = walkin.json()["data"]["visit_code_details"]["visit_code"]

    redeem = client.post("/api/v1/kiosk/redeem", json={"visit_code": visit_code})
    assert redeem.status_code == 200
    pt_token = redeem.json()["data"]["patient_token"]
    return enc_id, {"Authorization": f"Bearer {pt_token}"}


def test_consent_enforcement_and_withdrawal(
    client: TestClient,
    demo_credentials: dict[str, str],
    db_session: Session,
) -> None:
    rec_headers = _login_bearer(client, "reception.demo", demo_credentials["password"])
    gen_med = db_session.scalar(select(Department).where(Department.code == "GEN_MED"))
    patient = db_session.scalar(select(Patient).order_by(Patient.id.asc()))
    assert gen_med is not None and patient is not None

    enc_id, pt_headers = _create_walkin_and_redeem(client, rec_headers, patient.id, gen_med.id, "en")

    # Cannot save answers before consent is accepted
    before_consent = client.put(
        f"/api/v1/intake/encounters/{enc_id}/answers",
        json={
            "answers": [
                {
                    "section": "present_illness",
                    "question_key": "chief_complaint",
                    "question_label_snapshot": "Main concern",
                    "answer_state": "reported_present",
                    "original_text": "Fever since yesterday",
                }
            ]
        },
        headers=pt_headers,
    )
    assert before_consent.status_code == 403

    # Declining consent also blocks intake answers
    declined = client.post(
        f"/api/v1/intake/encounters/{enc_id}/consent",
        json={"accepted": False, "language": "en", "consent_version": "1.0"},
        headers=pt_headers,
    )
    assert declined.status_code == 200
    assert declined.json()["data"]["accepted"] is False
    assert (
        client.post(f"/api/v1/intake/encounters/{enc_id}/submit", headers=pt_headers).status_code == 403
    )

    # Accepting consent permits saving answers, and withdrawing consent blocks further saves
    accepted = client.post(
        f"/api/v1/intake/encounters/{enc_id}/consent",
        json={"accepted": True, "language": "hi", "consent_version": "1.0"},
        headers=pt_headers,
    )
    assert accepted.status_code == 200
    assert accepted.json()["data"]["accepted"] is True

    saved = client.put(
        f"/api/v1/intake/encounters/{enc_id}/answers",
        json={
            "answers": [
                {
                    "section": "present_illness",
                    "question_key": "chief_complaint",
                    "question_label_snapshot": "मुख्य समस्या",
                    "answer_state": "reported_present",
                    "original_text": "दो दिन से बुखार और खांसी",
                    "language": "hi",
                }
            ]
        },
        headers=pt_headers,
    )
    assert saved.status_code == 200

    withdrawn = client.post(f"/api/v1/intake/encounters/{enc_id}/consent/withdraw", headers=pt_headers)
    assert withdrawn.status_code == 200
    assert withdrawn.json()["data"]["withdrawn_at"] is not None

    after_withdraw = client.put(
        f"/api/v1/intake/encounters/{enc_id}/answers",
        json={
            "answers": [
                {
                    "section": "present_illness",
                    "question_key": "onset",
                    "question_label_snapshot": "शुरुआत",
                    "answer_state": "reported_present",
                    "answer_value_json": {"choice": "gradual"},
                    "language": "hi",
                }
            ]
        },
        headers=pt_headers,
    )
    assert after_withdraw.status_code == 403


def test_bilingual_interview_persistence_correction_ros_and_allergy_sync(
    client: TestClient,
    demo_credentials: dict[str, str],
    db_session: Session,
) -> None:
    rec_headers = _login_bearer(client, "reception.demo", demo_credentials["password"])
    ent = db_session.scalar(select(Department).where(Department.code == "ENT"))
    patients = db_session.scalars(select(Patient).order_by(Patient.id.asc())).all()
    p3 = patients[2]  # Ananya Rao (Synthetic)
    assert ent is not None

    enc_id, pt_headers = _create_walkin_and_redeem(client, rec_headers, p3.id, ent.id, "hi")

    ws_before = client.get(f"/api/v1/intake/encounters/{enc_id}", headers=pt_headers)
    assert ws_before.status_code == 200
    ws_data = ws_before.json()["data"]
    assert ws_data["department_code"] == "ENT"
    tmpl_ver_id = ws_data["template_version_id"]
    assert tmpl_ver_id is not None

    assert (
        client.patch(
            f"/api/v1/intake/encounters/{enc_id}/language",
            json={"selected_language": "hi"},
            headers=pt_headers,
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/v1/intake/encounters/{enc_id}/consent",
            json={"accepted": True, "language": "hi"},
            headers=pt_headers,
        ).status_code
        == 200
    )

    # Missing required fields should fail validation on submit
    partial_save = client.put(
        f"/api/v1/intake/encounters/{enc_id}/answers",
        json={
            "template_version_id": tmpl_ver_id,
            "answers": [
                {
                    "section": "present_illness",
                    "question_key": "chief_complaint",
                    "question_label_snapshot": "मुख्य स्वास्थ्य समस्या",
                    "answer_state": "reported_present",
                    "original_text": "बाएं कान में तेज़ दर्द और गले में खराश",
                    "language": "hi",
                }
            ],
        },
        headers=pt_headers,
    )
    assert partial_save.status_code == 200
    assert client.post(f"/api/v1/intake/encounters/{enc_id}/submit", headers=pt_headers).status_code == 422

    # Save complete answers including explicit ROS states & conditional ENT ear side & allergy chip
    full_save = client.put(
        f"/api/v1/intake/encounters/{enc_id}/answers",
        json={
            "template_version_id": tmpl_ver_id,
            "answers": [
                {
                    "section": "present_illness",
                    "question_key": "chief_complaint",
                    "question_label_snapshot": "मुख्य स्वास्थ्य समस्या",
                    "answer_state": "reported_present",
                    "original_text": "बाएं कान में दर्द और हल्का बुखार",
                    "language": "hi",
                },
                {
                    "section": "present_illness",
                    "question_key": "onset",
                    "question_label_snapshot": "कैसे शुरू हुआ",
                    "answer_state": "reported_present",
                    "answer_value_json": {"choice": "sudden"},
                    "language": "hi",
                },
                {
                    "section": "present_illness",
                    "question_key": "duration",
                    "question_label_snapshot": "कितने समय से",
                    "answer_state": "reported_present",
                    "answer_value_json": {"selected": ["1_3_days"], "text": "2 दिन"},
                    "original_text": "2 दिन",
                    "language": "hi",
                },
                {
                    "section": "department_specific",
                    "question_key": "ent_symptoms",
                    "question_label_snapshot": "ईएनटी लक्षण",
                    "answer_state": "reported_present",
                    "answer_value_json": {"selected": ["ear_pain", "sore_throat"]},
                    "language": "hi",
                },
                {
                    "section": "department_specific",
                    "question_key": "ent_affected_side",
                    "question_label_snapshot": "कौन सा कान प्रभावित है",
                    "answer_state": "reported_present",
                    "answer_value_json": {"choice": "left"},
                    "language": "hi",
                },
                {
                    "section": "medical_history",
                    "question_key": "known_allergies",
                    "question_label_snapshot": "ज्ञात एलर्जी",
                    "answer_state": "reported_present",
                    "answer_value_json": {"selected": ["penicillin"]},
                    "original_text": "Amoxicillin से दाने",
                    "language": "hi",
                },
                {
                    "section": "review_of_systems",
                    "question_key": "ros_cardiovascular",
                    "question_label_snapshot": "हृदय एवं रक्तसंचार",
                    "answer_state": "reported_absent",
                    "language": "hi",
                },
                {
                    "section": "review_of_systems",
                    "question_key": "ros_neurological",
                    "question_label_snapshot": "तंत्रिका तंत्र",
                    "answer_state": "unable_to_answer",
                    "language": "hi",
                },
            ],
        },
        headers=pt_headers,
    )
    assert full_save.status_code == 200

    submit_resp = client.post(f"/api/v1/intake/encounters/{enc_id}/submit", headers=pt_headers)
    assert submit_resp.status_code == 200
    assert submit_resp.json()["data"]["status"] == "intake_completed"

    # Verify Devanagari wording and explicit ROS states persisted accurately
    stored_cc = db_session.scalar(
        select(InterviewAnswer).where(
            InterviewAnswer.encounter_id == enc_id,
            InterviewAnswer.question_key == "chief_complaint",
        )
    )
    assert stored_cc is not None
    assert stored_cc.original_text == "बाएं कान में दर्द और हल्का बुखार"

    stored_ros = db_session.scalar(
        select(InterviewAnswer).where(
            InterviewAnswer.encounter_id == enc_id,
            InterviewAnswer.question_key == "ros_neurological",
        )
    )
    assert stored_ros is not None
    assert stored_ros.answer_state == "unable_to_answer"

    # Verify patient-reported allergy synced non-destructively
    synced_allergy = db_session.scalar(
        select(Allergy).where(Allergy.encounter_id == enc_id, Allergy.source == "patient_reported")
    )
    assert synced_allergy is not None
    assert "Penicillin" in synced_allergy.allergen_name

    # Verify patient status view works and preserves selected Hindi language
    status_resp = client.get(f"/api/v1/intake/encounters/{enc_id}/status", headers=pt_headers)
    assert status_resp.status_code == 200
    assert status_resp.json()["data"]["selected_language"] == "hi"
    assert status_resp.json()["data"]["consent_accepted"] is True


def test_deterministic_emergency_warnings_and_patient_isolation(
    client: TestClient,
    demo_credentials: dict[str, str],
    db_session: Session,
    session_factory: sessionmaker[Session],
) -> None:
    rec_headers = _login_bearer(client, "reception.demo", demo_credentials["password"])
    gen_med = db_session.scalar(select(Department).where(Department.code == "GEN_MED"))
    patients = db_session.scalars(select(Patient).order_by(Patient.id.asc())).all()
    assert gen_med is not None

    enc1_id, pt1_headers = _create_walkin_and_redeem(client, rec_headers, patients[0].id, gen_med.id, "en")
    enc2_id, _pt2_headers = _create_walkin_and_redeem(client, rec_headers, patients[1].id, gen_med.id, "en")

    # Patient 1 cannot read or modify Patient 2's encounter
    assert client.get(f"/api/v1/intake/encounters/{enc2_id}", headers=pt1_headers).status_code == 403
    assert client.get(f"/api/v1/intake/encounters/{enc2_id}/status", headers=pt1_headers).status_code == 403

    assert (
        client.post(
            f"/api/v1/intake/encounters/{enc1_id}/consent",
            json={"accepted": True, "language": "en"},
            headers=pt1_headers,
        ).status_code
        == 200
    )

    # Trigger deterministic chest pain + breathing difficulty rule without AI/OCR
    warn_save = client.put(
        f"/api/v1/intake/encounters/{enc1_id}/answers",
        json={
            "answers": [
                {
                    "section": "present_illness",
                    "question_key": "chief_complaint",
                    "question_label_snapshot": "Main concern",
                    "answer_state": "reported_present",
                    "original_text": "Sudden chest pain and slurred speech",
                },
                {
                    "section": "department_specific",
                    "question_key": "gen_med_symptoms",
                    "question_label_snapshot": "Symptoms",
                    "answer_state": "reported_present",
                    "answer_value_json": {"selected": ["chest_pain", "breathing_difficulty"]},
                },
            ]
        },
        headers=pt1_headers,
    )
    assert warn_save.status_code == 200
    notice = warn_save.json()["data"]["emergency_notice"]
    assert notice["has_active_warning"] is True
    assert "NOT an emergency service" in notice["disclaimer_en"]
    rule_ids = {w["rule_id"] for w in notice["warnings"]}
    assert "DEMO_CHEST_PAIN_DYSPNEA" in rule_ids
    assert "DEMO_STROKE_LIKE" in rule_ids

    db_events = db_session.scalars(
        select(RedFlagEvent).where(RedFlagEvent.encounter_id == enc1_id)
    ).all()
    assert len(db_events) == 2
    assert all(ev.is_demo_rule is True for ev in db_events)

    # Once encounter moves to reviewed, patient can no longer edit intake answers
    with session_factory() as s:
        enc = s.get(Encounter, enc1_id)
        assert enc is not None
        enc.status = "reviewed"
        s.commit()

    locked_edit = client.put(
        f"/api/v1/intake/encounters/{enc1_id}/answers",
        json={
            "answers": [
                {
                    "section": "present_illness",
                    "question_key": "chief_complaint",
                    "question_label_snapshot": "Main concern",
                    "answer_state": "reported_present",
                    "original_text": "Attempted edit after doctor review",
                }
            ]
        },
        headers=pt1_headers,
    )
    assert locked_edit.status_code == 403
