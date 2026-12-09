from datetime import date, datetime, timedelta, timezone

from backend.app.core.rate_limit import login_rate_limiter


def _login_headers(client, email: str, password: str = "TestDemoPass@2026") -> dict:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_opd_vitals_rbac_rx_pdf_and_queue_board(client):
    login_rate_limiter.clear_all()
    p1_headers = _login_headers(client, "patient1@medicare.demo")
    p2_headers = _login_headers(client, "patient2@medicare.demo")
    r_headers = _login_headers(client, "reception@medicare.demo")
    sharma_headers = _login_headers(client, "dr.sharma@medicare.demo")
    mehta_headers = _login_headers(client, "dr.mehta@medicare.demo")

    doctors = client.get("/api/v1/appointments/doctors").json()["data"]
    sharma_doc = next(d for d in doctors if "Sharma" in d["full_name"])
    visit_day = (date.today() + timedelta(days=14)).isoformat()

    slots = client.get(
        f"/api/v1/appointments/doctors/{sharma_doc['id']}/slots",
        params={"date": visit_day},
    ).json()["data"]
    slot_start = next(s["start_time"] for s in slots if s["is_available"])

    appt = client.post(
        "/api/v1/appointments/book",
        json={
            "doctor_id": sharma_doc["id"],
            "date": visit_day,
            "start_time": slot_start,
            "reason": "Routine vitals check",
        },
        headers=p1_headers,
    ).json()["data"]
    appt_id = appt["id"]

    # Unauthenticated vitals blocked
    assert client.get(f"/api/v1/consultations/{appt_id}/vitals").status_code == 401
    # Patient cannot write vitals
    assert (
        client.put(
            f"/api/v1/consultations/{appt_id}/vitals",
            json={"systolic_bp": 120, "diastolic_bp": 80},
            headers=p1_headers,
        ).status_code
        == 403
    )
    # Other doctor cannot read or write vitals
    assert client.get(f"/api/v1/consultations/{appt_id}/vitals", headers=mehta_headers).status_code == 403
    assert (
        client.put(
            f"/api/v1/consultations/{appt_id}/vitals",
            json={"systolic_bp": 120},
            headers=mehta_headers,
        ).status_code
        == 403
    )

    # Reception records initial triage vitals
    rec_vitals = client.put(
        f"/api/v1/consultations/{appt_id}/vitals",
        json={
            "systolic_bp": 128,
            "diastolic_bp": 84,
            "pulse_bpm": 78,
            "temperature_f": 99.4,
            "spo2_pct": 98,
            "weight_kg": 69.5,
            "respiratory_rate": 16,
            "clinical_note": "Alert and comfortable at triage",
        },
        headers=r_headers,
    )
    assert rec_vitals.status_code == 200, rec_vitals.text
    v_data = rec_vitals.json()["data"]
    assert v_data["systolic_bp"] == 128
    assert v_data["spo2_pct"] == 98

    # Owning patient can read vitals; other patient blocked 403
    assert client.get(f"/api/v1/consultations/{appt_id}/vitals", headers=p1_headers).json()["data"]["pulse_bpm"] == 78
    assert client.get(f"/api/v1/consultations/{appt_id}/vitals", headers=p2_headers).status_code == 403

    # Start consultation -> Queue Board shows IN_CONSULTATION with zero PHI
    assert client.post(f"/api/v1/consultations/{appt_id}/start", headers=sharma_headers).status_code == 200
    board_res = client.get("/api/v1/appointments/queue-board", params={"date": visit_day})
    assert board_res.status_code == 200
    board_items = board_res.json()["data"]
    assert len(board_items) >= 1
    first_item = board_items[0]
    assert first_item["token_number"] == appt["token_number"]
    assert first_item["status"] == "in_consultation"
    assert "patient_name" not in first_item
    assert "patient_ref" not in first_item
    assert "reason" not in first_item

    # Issue prescription and verify vitals carry onto RxOut & PDF renders cleanly
    rx_res = client.put(
        f"/api/v1/prescriptions/appointment/{appt_id}",
        json={
            "diagnosis": "Mild viral rhinitis (Demo)",
            "notes": "Monitor fever chart.",
            "items": [
                {
                    "medicine_name": "Tab Paracetamol 500mg",
                    "dosage": "1 tab",
                    "frequency": "SOS",
                    "duration": "3 days",
                    "instructions": "After food",
                }
            ],
            "action": "issue",
        },
        headers=sharma_headers,
    )
    assert rx_res.status_code == 200
    rx_out = rx_res.json()["data"]
    assert rx_out["vitals"] is not None
    assert rx_out["vitals"]["systolic_bp"] == 128

    pdf_res = client.get(f"/api/v1/prescriptions/{rx_out['id']}/pdf", headers=p1_headers)
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF-")


def test_expanded_analytics_channels_and_prescriptions(client):
    login_rate_limiter.clear_all()
    assert client.get("/api/v1/analytics/dashboard").status_code == 401
    sharma_headers = _login_headers(client, "dr.sharma@medicare.demo")
    res = client.get("/api/v1/analytics/dashboard", headers=sharma_headers)
    assert res.status_code == 200
    data = res.json()["data"]
    metrics = data["metrics"]
    assert metrics["total_appointments"] >= 1
    assert (metrics["total_prescriptions_issued"] + metrics["total_prescriptions_draft"]) >= 2
    assert len(data["booking_channel_distribution"]) >= 1
    assert len(data["intake_channel_distribution"]) >= 1
    assert len(data["prescription_status_distribution"]) == 2


def test_bugfix_regressions_tokens_standalone_vitals_height_and_user_delete(client, db_session):
    login_rate_limiter.clear_all()
    p1_headers = _login_headers(client, "patient1@medicare.demo")
    sharma_headers = _login_headers(client, "dr.sharma@medicare.demo")
    admin_headers = _login_headers(client, "superadmin@medicare.demo")

    # 1. Booking today must not collide with seeded OPD-009 / OPD-010 tokens
    doctors = client.get("/api/v1/appointments/doctors").json()["data"]
    rao_doc = next(d for d in doctors if "Rao" in d["full_name"])
    ist_tz = timezone(timedelta(hours=5, minutes=30))
    today_str = datetime.now(ist_tz).date().isoformat()
    today_slots = client.get(
        f"/api/v1/appointments/doctors/{rao_doc['id']}/slots",
        params={"date": today_str},
    ).json()["data"]
    open_today = next((s["start_time"] for s in today_slots if s["is_available"]), None)
    if open_today:
        booked_today = client.post(
            "/api/v1/appointments/book",
            json={"doctor_id": rao_doc["id"], "date": today_str, "start_time": open_today},
            headers=p1_headers,
        )
        assert booked_today.status_code == 201, booked_today.text
        tok = booked_today.json()["data"]["token_number"]
        assert tok not in ("OPD-009", "OPD-010"), f"Token collided with seeded today row: {tok}"

    # 2. Standalone kiosk returns scoped kiosk_token and functions cleanly without portal auth
    standalone = client.post(
        "/api/v1/kiosk/standalone",
        json={"full_name": "Standalone WalkIn Test", "age": 30, "gender": "Female", "preferred_language": "hi"},
    )
    assert standalone.status_code == 201, standalone.text
    s_data = standalone.json()["data"]
    assert s_data["kiosk_token"]
    k_headers = {"Authorization": f"Bearer {s_data['kiosk_token']}"}
    sess_res = client.get("/api/v1/kiosk/session", headers=k_headers)
    assert sess_res.status_code == 200
    assert sess_res.json()["data"]["encounter_id"] == s_data["encounter_id"]

    # 3. Note-only + height_cm vitals + Hindi diagnosis PDF renders cleanly
    future_day = (date.today() + timedelta(days=18)).isoformat()
    f_slots = client.get(
        f"/api/v1/appointments/doctors/{rao_doc['id']}/slots",
        params={"date": future_day},
    ).json()["data"]
    f_slot = next(s["start_time"] for s in f_slots if s["is_available"])
    f_appt = client.post(
        "/api/v1/appointments/book",
        json={"doctor_id": rao_doc["id"], "date": future_day, "start_time": f_slot},
        headers=p1_headers,
    ).json()["data"]
    f_appt_id = f_appt["id"]

    rao_headers = _login_headers(client, "dr.rao@medicare.demo")
    assert client.post(f"/api/v1/consultations/{f_appt_id}/start", headers=rao_headers).status_code == 200
    v_res = client.put(
        f"/api/v1/consultations/{f_appt_id}/vitals",
        json={"height_cm": 171.5, "clinical_note": "बुखार नियंत्रण में"},
        headers=rao_headers,
    )
    assert v_res.status_code == 200
    assert v_res.json()["data"]["height_cm"] == 171.5

    rx_hi = client.put(
        f"/api/v1/prescriptions/appointment/{f_appt_id}",
        json={
            "diagnosis": "वायरल बुखार (डेमो हिंदी परीक्षण)",
            "notes": "पर्याप्त आराम और तरल पदार्थ लें।",
            "items": [
                {
                    "medicine_name": "Tab Paracetamol 500mg",
                    "dosage": "1 tab",
                    "frequency": "SOS",
                    "duration": "3 days",
                }
            ],
            "action": "issue",
        },
        headers=rao_headers,
    )
    assert rx_hi.status_code == 200
    pdf_res = client.get(f"/api/v1/prescriptions/{rx_hi.json()['data']['id']}/pdf", headers=rao_headers)
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF-")

    # 4. SuperAdmin deleting a patient removes the associated Patient record (no orphan left)
    new_pat = client.post(
        "/api/v1/auth/register/patient",
        json={
            "email": "orphan.check@medicare.demo",
            "password": "StrongPassword@123",
            "full_name": "Delete Orphan Check",
            "age": 27,
            "gender": "Male",
            "preferred_language": "en",
        },
    ).json()["data"]["user"]
    del_res = client.delete(f"/api/v1/admin/users/{new_pat['id']}", headers=admin_headers)
    assert del_res.status_code == 200
    from backend.app.models.patient import Patient

    assert db_session.query(Patient).filter(Patient.id == new_pat["patient_profile"]["id"]).first() is None
