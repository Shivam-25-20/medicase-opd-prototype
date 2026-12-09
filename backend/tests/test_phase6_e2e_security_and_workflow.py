from datetime import date, timedelta
import io

from backend.app.core.rate_limit import login_rate_limiter


def _login_headers(client, email: str, password: str = "TestDemoPass@2026") -> dict:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_complete_end_to_end_opd_journey_walkin_kiosk_summary_consult_rx(client):
    login_rate_limiter.clear_all()
    r_headers = _login_headers(client, "reception@medicare.demo")
    sharma_headers = _login_headers(client, "dr.sharma@medicare.demo")

    # 1. Reception registers walk-in patient with temporary portal password
    temp_pw = "TempPortal@2026"
    new_pw = "PatientOwnNew@2026"
    walkin_res = client.post(
        "/api/v1/reception/patients/walkin",
        json={
            "full_name": "E2E Walkin Patient",
            "age": 38,
            "gender": "Male",
            "preferred_language": "en",
            "contact_phone": "+91-9811112233",
            "blood_group": "O+",
            "temporary_password": temp_pw,
        },
        headers=r_headers,
    )
    assert walkin_res.status_code == 201, walkin_res.text
    walkin = walkin_res.json()["data"]
    patient_id = walkin["patient_id"]
    walkin_email = walkin["email"]

    # 2. Reception books appointment with Dr. Sharma and prints kiosk slip (no password printed)
    doctors = client.get("/api/v1/appointments/doctors").json()["data"]
    sharma_doc = next(d for d in doctors if "Sharma" in d["full_name"])
    target_day = (date.today() + timedelta(days=9)).isoformat()
    slots = client.get(
        f"/api/v1/appointments/doctors/{sharma_doc['id']}/slots",
        params={"date": target_day},
    ).json()["data"]
    slot_start = next(s["start_time"] for s in slots if s["is_available"])

    rec_book = client.post(
        "/api/v1/reception/appointments",
        json={
            "patient_id": patient_id,
            "doctor_id": sharma_doc["id"],
            "date": target_day,
            "start_time": slot_start,
            "reason": "E2E respiratory fever triage",
            "issue_kiosk_code": True,
        },
        headers=r_headers,
    )
    assert rec_book.status_code == 201, rec_book.text
    slip = rec_book.json()["data"]["kiosk_code_slip"]
    appt_id = slip["appointment_id"]
    kiosk_code = slip["kiosk_code"]

    # 3. Walk-in redeems single-use code on Hospital Digital Machine
    redeem = client.post("/api/v1/kiosk/redeem", json={"code": kiosk_code, "language": "en"})
    assert redeem.status_code == 200, redeem.text
    sess = redeem.json()["data"]
    enc_id = sess["encounter_id"]
    k_headers = {"Authorization": f"Bearer {sess['kiosk_token']}"}

    # Phase 6 hardening check: kiosk token cannot browse directory lists
    assert client.get("/api/v1/patients", headers=k_headers).status_code == 403
    assert client.get("/api/v1/encounters", headers=k_headers).status_code == 403

    # 4. Grant consent, submit Q&A, upload document + OCR extraction, complete encounter
    assert (
        client.post(
            "/api/v1/consents",
            json={
                "patient_id": patient_id,
                "encounter_id": enc_id,
                "consent_type": "intake_and_history",
                "language": "en",
                "consent_text": "Explicit synthetic kiosk consent granted.",
            },
            headers=k_headers,
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/v1/interviews/answers",
            json={
                "encounter_id": enc_id,
                "answers": [
                    {
                        "section": "chief_complaint",
                        "question_id": "cc_main",
                        "question_text_en": "Primary symptom",
                        "question_text_hi": "मुख्य लक्षण",
                        "answer_value": "Fever & Chills — 101F mild chills",
                        "input_method": "touch_choice",
                    }
                ],
            },
            headers=k_headers,
        ).status_code
        == 201
    )

    doc_res = client.post(
        "/api/v1/documents/upload",
        data={"encounter_id": str(enc_id), "doc_type": "lab_report"},
        files={"file": ("cbc.pdf", io.BytesIO(b"%PDF-1.4 synthetic cbc"), "application/pdf")},
        headers=k_headers,
    )
    assert doc_res.status_code == 201
    doc_id = doc_res.json()["data"]["id"]
    assert (
        client.post(
            f"/api/v1/documents/{doc_id}/extractions",
            data={"raw_text": "WBC 10,800/uL", "confidence": "91.0", "edited_by": "patient"},
            headers=k_headers,
        ).status_code
        == 200
    )

    comp = client.post(f"/api/v1/encounters/{enc_id}/complete", headers=k_headers)
    assert comp.status_code == 200
    assert comp.json()["data"]["status"] == "completed"

    # 5. Doctor sees delivered summary automatically in queue, starts consult, reviews & locks Rx
    q = client.get(
        "/api/v1/consultations/doctor/queue",
        params={"date": target_day},
        headers=sharma_headers,
    )
    assert q.status_code == 200
    row = next(r for r in q.json()["data"] if r["appointment_id"] == appt_id)
    assert row["intake_status"] == "summary_ready"
    assert row["summary_status"] == "draft"

    assert client.post(f"/api/v1/consultations/{appt_id}/start", headers=sharma_headers).status_code == 200
    assert (
        client.post(
            f"/api/v1/summaries/encounters/{enc_id}/review",
            json={"action": "review", "reviewed_by": "Dr. Ananya Sharma (Demo)", "clinician_notes": "Verified."},
            headers=sharma_headers,
        ).status_code
        == 200
    )

    rx_issue = client.put(
        f"/api/v1/prescriptions/appointment/{appt_id}",
        json={
            "diagnosis": "Viral febrile illness (E2E Demo)",
            "notes": "Hydration and temperature charting.",
            "items": [
                {
                    "medicine_name": "Tab Paracetamol 650mg",
                    "dosage": "1 tablet",
                    "frequency": "SOS fever > 100°F",
                    "duration": "3 days",
                    "instructions": "After food",
                }
            ],
            "action": "issue",
        },
        headers=sharma_headers,
    )
    assert rx_issue.status_code == 200
    rx_id = rx_issue.json()["data"]["id"]

    # 6. Walk-in logs into Patient Portal, updates forced temp password, views issued Rx & downloads PDF
    p_headers_tmp = _login_headers(client, walkin_email, temp_pw)
    # Phase 6 hardening check: patient cannot enumerate patient directory
    assert client.get("/api/v1/patients", headers=p_headers_tmp).status_code == 403
    assert client.post(
        "/api/v1/auth/change-password",
        json={"current_password": temp_pw, "new_password": new_pw},
        headers=p_headers_tmp,
    ).status_code == 200

    p_headers_new = _login_headers(client, walkin_email, new_pw)
    my_rxs = client.get("/api/v1/prescriptions/my", headers=p_headers_new)
    assert my_rxs.status_code == 200
    assert any(r["id"] == rx_id for r in my_rxs.json()["data"])
    assert client.get(f"/api/v1/prescriptions/{rx_id}/pdf", headers=p_headers_new).content.startswith(b"%PDF-")

    # 7. Reception prints issued Rx PDF for walk-in patient
    assert client.get(f"/api/v1/prescriptions/{rx_id}/pdf", headers=r_headers).content.startswith(b"%PDF-")


def test_list_encounters_doctor_and_patient_isolation(client):
    login_rate_limiter.clear_all()
    p1_headers = _login_headers(client, "patient1@medicare.demo")
    sharma_headers = _login_headers(client, "dr.sharma@medicare.demo")
    r_headers = _login_headers(client, "reception@medicare.demo")

    # Reception blocked from clinical encounter directory
    assert client.get("/api/v1/encounters", headers=r_headers).status_code == 403

    # Patient scoped strictly to own encounters (cannot peek another patient_id)
    p1_res = client.get("/api/v1/encounters?patient_id=9999", headers=p1_headers)
    assert p1_res.status_code == 200
    me_pid = client.get("/api/v1/auth/me", headers=p1_headers).json()["data"]["patient_profile"]["id"]
    for item in p1_res.json()["data"]["items"]:
        assert item["patient_id"] == me_pid

    # Doctor scoped strictly to own appointed encounters
    d_res = client.get("/api/v1/encounters", headers=sharma_headers)
    assert d_res.status_code == 200
    q_ids = {
        r["encounter_id"]
        for r in client.get("/api/v1/consultations/doctor/queue", headers=sharma_headers).json()["data"]
        if r["encounter_id"] is not None
    }
    for item in d_res.json()["data"]["items"]:
        assert item["id"] in q_ids
