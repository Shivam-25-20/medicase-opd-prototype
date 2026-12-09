from datetime import date, timedelta
import re

from backend.app.core.rate_limit import login_rate_limiter
from backend.app.models.appointment import KioskVisitCode
from backend.app.models.user import DoctorProfile, User


def _login_headers(client, email: str, password: str = "TestDemoPass@2026") -> dict:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_public_approved_doctors_excludes_pending(client, db_session):
    login_rate_limiter.clear_all()
    res = client.get("/api/v1/appointments/doctors")
    assert res.status_code == 200, res.text
    doctors = res.json()["data"]
    assert len(doctors) >= 3

    pending_user_ids = {
        row.user_id
        for row in db_session.query(DoctorProfile).filter(DoctorProfile.is_approved.is_(False)).all()
    }
    returned_user_ids = {d["user_id"] for d in doctors}
    assert returned_user_ids.isdisjoint(pending_user_ids)


def test_doctor_availability_crud_overlap_and_role_guard(client, db_session):
    login_rate_limiter.clear_all()

    # Patient cannot manage availability
    p_headers = _login_headers(client, "patient1@medicare.demo")
    assert client.get("/api/v1/appointments/doctors/my/availability", headers=p_headers).status_code == 403

    # Pending doctor cannot manage availability
    pending_doc = (
        db_session.query(DoctorProfile)
        .filter(DoctorProfile.is_approved.is_(False))
        .first()
    )
    if pending_doc:
        pending_user = db_session.query(User).filter(User.id == pending_doc.user_id).first()
        pend_headers = _login_headers(client, pending_user.email)
        assert client.get("/api/v1/appointments/doctors/my/availability", headers=pend_headers).status_code == 403

    # Approved doctor creates an evening window, gets 409 on overlap, toggles, deletes
    d_headers = _login_headers(client, "dr.sharma@medicare.demo")
    list_res = client.get("/api/v1/appointments/doctors/my/availability", headers=d_headers)
    assert list_res.status_code == 200
    assert len(list_res.json()["data"]) >= 1

    create_res = client.post(
        "/api/v1/appointments/doctors/my/availability",
        json={
            "day_of_week": 2,
            "start_time": "18:00:00",
            "end_time": "20:00:00",
            "slot_duration_mins": 30,
        },
        headers=d_headers,
    )
    assert create_res.status_code == 201, create_res.text
    rule_id = create_res.json()["data"]["id"]

    # Overlapping rule fails with 409
    overlap_res = client.post(
        "/api/v1/appointments/doctors/my/availability",
        json={
            "day_of_week": 2,
            "start_time": "19:00:00",
            "end_time": "20:30:00",
            "slot_duration_mins": 30,
        },
        headers=d_headers,
    )
    assert overlap_res.status_code == 409

    # Toggle active status
    toggle_res = client.patch(
        f"/api/v1/appointments/doctors/my/availability/{rule_id}/toggle",
        headers=d_headers,
    )
    assert toggle_res.status_code == 200
    assert toggle_res.json()["data"]["is_active"] is False

    # Delete rule
    del_res = client.delete(
        f"/api/v1/appointments/doctors/my/availability/{rule_id}",
        headers=d_headers,
    )
    assert del_res.status_code == 200


def test_online_slot_booking_duplicate_conflict_and_cancel_frees_slot(client):
    login_rate_limiter.clear_all()
    p1_headers = _login_headers(client, "patient1@medicare.demo")
    p2_headers = _login_headers(client, "patient2@medicare.demo")

    doctors = client.get("/api/v1/appointments/doctors").json()["data"]
    doctor_id = doctors[0]["id"]
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    yesterday = (date.today() - timedelta(days=1)).isoformat()

    # Past date rejected
    past_res = client.get(f"/api/v1/appointments/doctors/{doctor_id}/slots", params={"date": yesterday})
    assert past_res.status_code == 400

    # Slots returned for tomorrow
    slots_res = client.get(f"/api/v1/appointments/doctors/{doctor_id}/slots", params={"date": tomorrow})
    assert slots_res.status_code == 200
    open_slots = [s for s in slots_res.json()["data"] if s["is_available"]]
    assert len(open_slots) >= 2
    slot_a = open_slots[0]["start_time"]
    slot_b = open_slots[1]["start_time"]

    # Patient 1 books slot_a online
    book_res = client.post(
        "/api/v1/appointments/book",
        json={
            "doctor_id": doctor_id,
            "date": tomorrow,
            "start_time": slot_a,
            "reason": "Persistent mild headache",
        },
        headers=p1_headers,
    )
    assert book_res.status_code == 201, book_res.text
    appt = book_res.json()["data"]
    assert appt["booking_channel"] == "online"
    assert appt["status"] == "confirmed"
    assert appt["intake_status"] == "pending"
    appt_id = appt["id"]

    # Patient 1 cannot book a second appointment with same doctor same day (slot_b)
    same_day_res = client.post(
        "/api/v1/appointments/book",
        json={
            "doctor_id": doctor_id,
            "date": tomorrow,
            "start_time": slot_b,
            "reason": "Duplicate same-day request",
        },
        headers=p1_headers,
    )
    assert same_day_res.status_code == 409

    # Patient 2 cannot book slot_a while active
    conflict_res = client.post(
        "/api/v1/appointments/book",
        json={
            "doctor_id": doctor_id,
            "date": tomorrow,
            "start_time": slot_a,
            "reason": "General checkup",
        },
        headers=p2_headers,
    )
    assert conflict_res.status_code == 409

    # Patient 1 sees it in /my
    my_res = client.get("/api/v1/appointments/my", headers=p1_headers)
    assert my_res.status_code == 200
    assert any(row["id"] == appt_id for row in my_res.json()["data"])

    # Patient 1 cancels -> slot_a opens again for Patient 2
    cancel_res = client.post(f"/api/v1/appointments/{appt_id}/cancel", headers=p1_headers)
    assert cancel_res.status_code == 200
    assert cancel_res.json()["data"]["status"] == "cancelled"

    rebook_res = client.post(
        "/api/v1/appointments/book",
        json={
            "doctor_id": doctor_id,
            "date": tomorrow,
            "start_time": slot_a,
            "reason": "Rebooked after cancellation",
        },
        headers=p2_headers,
    )
    assert rebook_res.status_code == 201, rebook_res.text


def test_reception_walkin_booking_and_single_use_kiosk_codes(client, db_session):
    login_rate_limiter.clear_all()

    # Role guard: patient & doctor denied on /reception/*
    p_headers = _login_headers(client, "patient1@medicare.demo")
    d_headers = _login_headers(client, "dr.sharma@medicare.demo")
    assert client.get("/api/v1/reception/patients", headers=p_headers).status_code == 403
    assert client.get("/api/v1/reception/appointments", headers=d_headers).status_code == 403

    r_headers = _login_headers(client, "reception@medicare.demo")

    # 1. Register walk-in patient with Reception-set temporary portal password
    temp_pw = "WalkInTemp@9911"
    walkin_res = client.post(
        "/api/v1/reception/patients/walkin",
        json={
            "full_name": "Sunita Walkin Test",
            "age": 41,
            "gender": "Female",
            "preferred_language": "hi",
            "contact_phone": "+91-9800001122",
            "blood_group": "B+",
            "temporary_password": temp_pw,
        },
        headers=r_headers,
    )
    assert walkin_res.status_code == 201, walkin_res.text
    walkin = walkin_res.json()["data"]
    assert walkin["patient_ref"].startswith("SYN-P-")
    walkin_email = walkin["email"]

    # Walk-in patient can sign into portal with temporary password & sees must_change_password=True
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": walkin_email, "password": temp_pw},
    )
    assert login_res.status_code == 200
    assert login_res.json()["data"]["user"]["must_change_password"] is True

    # 2. Book walk-in appointment + issue MK-XXXX-XXXX kiosk code
    doctors = client.get("/api/v1/appointments/doctors").json()["data"]
    doctor_id = doctors[0]["id"]
    target_day = (date.today() + timedelta(days=2)).isoformat()
    slots = client.get(f"/api/v1/appointments/doctors/{doctor_id}/slots", params={"date": target_day}).json()["data"]
    slot_start = next(s["start_time"] for s in slots if s["is_available"])

    rec_appt_res = client.post(
        "/api/v1/reception/appointments",
        json={
            "patient_id": walkin["patient_id"],
            "doctor_id": doctor_id,
            "date": target_day,
            "start_time": slot_start,
            "reason": "Walk-in knee discomfort",
            "issue_kiosk_code": True,
        },
        headers=r_headers,
    )
    assert rec_appt_res.status_code == 201, rec_appt_res.text
    payload = rec_appt_res.json()["data"]
    appt_id = payload["appointment_id"]
    slip1 = payload["kiosk_code_slip"]
    assert slip1 is not None
    assert re.match(r"^MK-[A-Z0-9]{4}-[A-Z0-9]{4}$", slip1["kiosk_code"])
    code_id_1 = slip1["code_id"]

    # 3. Re-issuing code revokes prior active code
    reissue_res = client.post(
        f"/api/v1/reception/appointments/{appt_id}/kiosk-code",
        headers=r_headers,
    )
    assert reissue_res.status_code == 200, reissue_res.text
    slip2 = reissue_res.json()["data"]
    assert slip2["code_id"] != code_id_1
    assert slip2["kiosk_code"] != slip1["kiosk_code"]

    db_session.expire_all()
    c1_row = db_session.query(KioskVisitCode).filter(KioskVisitCode.id == code_id_1).first()
    assert c1_row.is_revoked is True

    # 4. Reception queue shows active code hint for code_id_2
    q_res = client.get(
        "/api/v1/reception/appointments",
        params={"date": target_day},
        headers=r_headers,
    )
    assert q_res.status_code == 200
    row = next(r for r in q_res.json()["data"] if r["appointment_id"] == appt_id)
    assert row["active_kiosk_code_id"] == slip2["code_id"]

    # 5. Explicitly revoke code_id_2
    rev_res = client.post(
        f"/api/v1/reception/kiosk-codes/{slip2['code_id']}/revoke",
        headers=r_headers,
    )
    assert rev_res.status_code == 200

    q_res2 = client.get(
        "/api/v1/reception/appointments",
        params={"date": target_day},
        headers=r_headers,
    )
    row2 = next(r for r in q_res2.json()["data"] if r["appointment_id"] == appt_id)
    assert row2["active_kiosk_code_id"] is None


def test_fifteen_minute_slots_and_online_booking_kiosk_code_option(client):
    login_rate_limiter.clear_all()
    p1_headers = _login_headers(client, "patient1@medicare.demo")
    p2_headers = _login_headers(client, "patient2@medicare.demo")

    doctors = client.get("/api/v1/appointments/doctors").json()["data"]
    doctor_id = doctors[0]["id"]
    future_day = (date.today() + timedelta(days=11)).isoformat()

    slots = client.get(
        f"/api/v1/appointments/doctors/{doctor_id}/slots",
        params={"date": future_day},
    ).json()["data"]
    assert len(slots) >= 4
    first_slot = slots[0]
    from datetime import datetime as _dt
    t1 = _dt.strptime(first_slot["start_time"], "%H:%M")
    t2 = _dt.strptime(first_slot["end_time"], "%H:%M")
    assert int((t2 - t1).total_seconds() // 60) == 15

    # Patient 1 books online AND selects Hospital Digital Machine option directly
    book_res = client.post(
        "/api/v1/appointments/book",
        json={
            "doctor_id": doctor_id,
            "date": future_day,
            "start_time": first_slot["start_time"],
            "reason": "Online booking opting into digital machine",
            "issue_kiosk_code": True,
        },
        headers=p1_headers,
    )
    assert book_res.status_code == 201, book_res.text
    appt = book_res.json()["data"]
    assert appt["issued_kiosk_slip"] is not None
    code1 = appt["issued_kiosk_slip"]["kiosk_code"]
    assert re.match(r"^MK-[A-Z0-9]{4}-[A-Z0-9]{4}$", code1)

    # Another patient cannot mint a kiosk code for Patient 1's appointment
    assert client.post(f"/api/v1/appointments/{appt['id']}/kiosk-code", headers=p2_headers).status_code == 403

    # Patient 1 can re-issue kiosk code via My Scheduled Visits -> redeems cleanly on kiosk machine
    reissue = client.post(f"/api/v1/appointments/{appt['id']}/kiosk-code", headers=p1_headers)
    assert reissue.status_code == 200
    code2 = reissue.json()["data"]["kiosk_code"]
    assert code2 != code1

    assert client.post("/api/v1/kiosk/redeem", json={"code": code1, "language": "en"}).status_code == 403
    redeem = client.post("/api/v1/kiosk/redeem", json={"code": code2, "language": "hi"})
    assert redeem.status_code == 200
    assert redeem.json()["data"]["intake_channel"] == "kiosk_machine"
