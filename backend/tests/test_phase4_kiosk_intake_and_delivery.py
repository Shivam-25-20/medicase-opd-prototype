from datetime import date, timedelta

from backend.app.core.rate_limit import login_rate_limiter


def _login_headers(client, email: str, password: str = "TestDemoPass@2026") -> dict:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_online_intake_auto_delivery_and_strict_isolation(client):
    login_rate_limiter.clear_all()
    p1_headers = _login_headers(client, "patient1@medicare.demo")
    p2_headers = _login_headers(client, "patient2@medicare.demo")
    r_headers = _login_headers(client, "reception@medicare.demo")
    sharma_headers = _login_headers(client, "dr.sharma@medicare.demo")

    doctors = client.get("/api/v1/appointments/doctors").json()["data"]
    sharma_doc = next(d for d in doctors if "Sharma" in d["full_name"])

    target_day = (date.today() + timedelta(days=4)).isoformat()
    slots = client.get(
        f"/api/v1/appointments/doctors/{sharma_doc['id']}/slots",
        params={"date": target_day},
    ).json()["data"]
    slot_start = next(s["start_time"] for s in slots if s["is_available"])

    # Patient 1 books online appointment with Dr. Sharma
    book_res = client.post(
        "/api/v1/appointments/book",
        json={
            "doctor_id": sharma_doc["id"],
            "date": target_day,
            "start_time": slot_start,
            "reason": "Intermittent migraine checkup",
        },
        headers=p1_headers,
    )
    assert book_res.status_code == 201, book_res.text
    appt_id = book_res.json()["data"]["id"]
    patient_id = book_res.json()["data"]["patient_id"]

    # Another patient cannot start intake for Patient 1's appointment
    assert (
        client.post(f"/api/v1/appointments/{appt_id}/start-intake", headers=p2_headers).status_code
        == 403
    )

    # Patient 1 starts online pre-visit intake
    start_res = client.post(
        f"/api/v1/appointments/{appt_id}/start-intake",
        headers=p1_headers,
    )
    assert start_res.status_code == 200, start_res.text
    sess = start_res.json()["data"]
    assert sess["session_mode"] == "online_patient"
    assert sess["intake_channel"] == "online"
    assert sess["intake_status"] == "in_progress"
    enc_id = sess["encounter_id"]

    # Cross-role & cross-patient isolation verified
    assert client.get(f"/api/v1/encounters/{enc_id}", headers=p2_headers).status_code == 403
    assert client.get(f"/api/v1/encounters/{enc_id}", headers=r_headers).status_code == 403

    # Grant explicit intake consent (idempotent/fresh for this flow)
    consent_res = client.post(
        "/api/v1/consents",
        json={
            "patient_id": patient_id,
            "encounter_id": enc_id,
            "consent_type": "intake_and_history",
            "language": "en",
            "consent_text": "I explicitly consent to clinical summary organization.",
        },
        headers=p1_headers,
    )
    assert consent_res.status_code == 201

    # Submit answers
    ans_res = client.post(
        "/api/v1/interviews/answers",
        json={
            "encounter_id": enc_id,
            "answers": [
                {
                    "section": "chief_complaint",
                    "question_id": "cc_main",
                    "question_text_en": "Primary health issue",
                    "question_text_hi": "मुख्य स्वास्थ्य समस्या",
                    "answer_value": "Headache & Dizziness — throbbing left temple headache",
                    "input_method": "touch_choice",
                },
                {
                    "section": "chief_complaint",
                    "question_id": "cc_duration",
                    "question_text_en": "Duration",
                    "question_text_hi": "अवधि",
                    "answer_value": "4 to 7 days",
                    "input_method": "touch_choice",
                },
            ],
        },
        headers=p1_headers,
    )
    assert ans_res.status_code == 201

    # Complete encounter -> MUST auto-generate and deliver draft summary to Dr. Sharma
    comp_res = client.post(f"/api/v1/encounters/{enc_id}/complete", headers=p1_headers)
    assert comp_res.status_code == 200
    assert comp_res.json()["data"]["status"] == "completed"

    # Verify Dr. Sharma's Consultation Queue now shows summary_ready and chief complaint preview
    q_res = client.get(
        "/api/v1/consultations/doctor/queue",
        params={"date": target_day},
        headers=sharma_headers,
    )
    assert q_res.status_code == 200, q_res.text
    row = next(r for r in q_res.json()["data"] if r["appointment_id"] == appt_id)
    assert row["intake_status"] == "summary_ready"
    assert row["intake_channel"] == "online"
    assert row["summary_id"] is not None
    assert row["summary_status"] == "draft"
    assert "Headache" in (row["chief_complaint_preview"] or "")

    # Patient cannot mark a summary reviewed
    assert (
        client.post(
            f"/api/v1/summaries/encounters/{enc_id}/review",
            json={"action": "review", "reviewed_by": "Patient Hacker"},
            headers=p1_headers,
        ).status_code
        == 403
    )

    # Dr. Sharma starts consultation -> status transitions to in_consultation
    cons_start = client.post(f"/api/v1/consultations/{appt_id}/start", headers=sharma_headers)
    assert cons_start.status_code == 200
    assert cons_start.json()["data"]["status"] == "in_consultation"


def test_kiosk_single_use_code_redemption_hindi_red_flag_and_doctor_isolation(client):
    login_rate_limiter.clear_all()
    r_headers = _login_headers(client, "reception@medicare.demo")
    sharma_headers = _login_headers(client, "dr.sharma@medicare.demo")

    # Find patients and a second approved doctor (not Dr. Sharma)
    patients = client.get("/api/v1/reception/patients", headers=r_headers).json()["data"]
    p_rec = next(p for p in patients if p["patient_ref"] == "SYN-P-1002")

    doctors = client.get("/api/v1/appointments/doctors").json()["data"]
    other_doc = next(d for d in doctors if "Sharma" not in d["full_name"])

    target_day = (date.today() + timedelta(days=5)).isoformat()
    slots = client.get(
        f"/api/v1/appointments/doctors/{other_doc['id']}/slots",
        params={"date": target_day},
    ).json()["data"]
    slot_start = next(s["start_time"] for s in slots if s["is_available"])

    rec_res = client.post(
        "/api/v1/reception/appointments",
        json={
            "patient_id": p_rec["patient_id"],
            "doctor_id": other_doc["id"],
            "date": target_day,
            "start_time": slot_start,
            "reason": "Walk-in chest discomfort triage",
            "issue_kiosk_code": True,
        },
        headers=r_headers,
    )
    assert rec_res.status_code == 201, rec_res.text
    slip = rec_res.json()["data"]["kiosk_code_slip"]
    kiosk_code = slip["kiosk_code"]
    appt_id = slip["appointment_id"]

    # Bad code fails with 404
    assert client.post("/api/v1/kiosk/redeem", json={"code": "MK-0000-0000", "language": "hi"}).status_code == 404

    # Redeem valid single-use code on Hospital Digital Machine in Hindi
    redeem_res = client.post(
        "/api/v1/kiosk/redeem",
        json={"code": kiosk_code.lower(), "language": "hi"},
    )
    assert redeem_res.status_code == 200, redeem_res.text
    sess = redeem_res.json()["data"]
    assert sess["session_mode"] == "kiosk_code"
    assert sess["intake_channel"] == "kiosk_machine"
    assert sess["language"] == "hi"
    kiosk_token = sess["kiosk_token"]
    enc_id = sess["encounter_id"]
    k_headers = {"Authorization": f"Bearer {kiosk_token}"}

    # Second redemption attempt with same single-use code fails with 409 Conflict
    reuse_res = client.post("/api/v1/kiosk/redeem", json={"code": kiosk_code, "language": "en"})
    assert reuse_res.status_code == 409

    # Kiosk session cannot access another encounter (encounter 1)
    assert client.get("/api/v1/encounters/1", headers=k_headers).status_code == 403

    # Kiosk session cannot perform doctor summary review
    assert (
        client.post(
            f"/api/v1/summaries/encounters/{enc_id}/review",
            json={"action": "review", "reviewed_by": "Kiosk"},
            headers=k_headers,
        ).status_code
        == 403
    )

    # Kiosk flow: verify /kiosk/session, grant consent, submit red-flag symptoms, complete
    sess_check = client.get("/api/v1/kiosk/session", headers=k_headers)
    assert sess_check.status_code == 200
    assert sess_check.json()["data"]["encounter_id"] == enc_id

    consent_res = client.post(
        "/api/v1/consents",
        json={
            "patient_id": p_rec["patient_id"],
            "encounter_id": enc_id,
            "consent_type": "intake_and_history",
            "language": "hi",
            "consent_text": "मैं क्लिनिकल इतिहास साक्षात्कार के लिए सहमति देता हूं।",
        },
        headers=k_headers,
    )
    assert consent_res.status_code == 201

    ans_res = client.post(
        "/api/v1/interviews/answers",
        json={
            "encounter_id": enc_id,
            "answers": [
                {
                    "section": "chief_complaint",
                    "question_id": "cc_main",
                    "question_text_en": "Primary symptom",
                    "question_text_hi": "मुख्य लक्षण",
                    "answer_value": "Acute chest pain with breathing difficulty and sweating",
                    "input_method": "touch_choice",
                }
            ],
        },
        headers=k_headers,
    )
    assert ans_res.status_code == 201
    assert ans_res.json()["data"]["red_flag_evaluation"]["has_red_flags"] is True

    comp_res = client.post(f"/api/v1/encounters/{enc_id}/complete", headers=k_headers)
    assert comp_res.status_code == 200
    assert comp_res.json()["data"]["has_red_flags"] is True

    # Dr. Sharma cannot access other doctor's consultation or encounter
    assert client.post(f"/api/v1/consultations/{appt_id}/start", headers=sharma_headers).status_code == 403
    assert client.get(f"/api/v1/encounters/{enc_id}", headers=sharma_headers).status_code == 403
    sharma_q = client.get("/api/v1/consultations/doctor/queue", headers=sharma_headers).json()["data"]
    assert all(r["appointment_id"] != appt_id for r in sharma_q)
