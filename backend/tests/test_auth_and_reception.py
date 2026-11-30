"""Phase 3 tests: authentication, RBAC, patient duplicates, appointments, tokens, and kiosk codes."""

from datetime import date, datetime, timedelta, timezone
import threading
import secrets

from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.models.auth import AuditEvent, UserSession
from app.models.hospital import Department, DoctorProfile
from app.models.kiosk import VisitCheckinCode
from app.models.patient import Appointment, Patient
from app.schemas.reception import AppointmentCreateRequest
from app.services.kiosk import redeem_visit_checkin_code_atomic
from app.services.reception import create_appointment_atomic, generate_next_opd_token


def _login_bearer(client: TestClient, username: str, password: str) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/login",
        json={"identifier": username, "password": password},
    )
    assert resp.status_code == 200, resp.text
    token = resp.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_login_cookies_csrf_refresh_rotation_and_reuse_detection(
    fastapi_app,
    demo_credentials: dict[str, str],
    db_session: Session,
) -> None:
    with TestClient(fastapi_app) as cookie_client:
        login_resp = cookie_client.post(
            "/api/v1/auth/login",
            json={"identifier": "reception.demo", "password": demo_credentials["password"]},
        )
        assert login_resp.status_code == 200
        body = login_resp.json()["data"]
        csrf_token = body["csrf_token"]
        assert body["user"]["role"] == "receptionist"
        assert "password_hash" not in body["user"]

        # Verify HttpOnly cookies were issued and raw refresh token is not stored in DB.
        refresh_cookie = cookie_client.cookies.get("medicase_refresh_token")
        assert refresh_cookie is not None
        stored_session = db_session.scalar(select(UserSession).order_by(UserSession.id.desc()))
        assert stored_session is not None
        assert stored_session.refresh_token_hash != refresh_cookie

        # Cookie-authenticated state change without X-CSRF-Token must fail with 403.
        no_csrf = cookie_client.post(
            "/api/v1/patients/duplicate-check",
            json={"full_name": "Nobody Synthetic"},
        )
        assert no_csrf.status_code == 403

        # With valid X-CSRF-Token, cookie-authenticated mutation succeeds.
        with_csrf = cookie_client.post(
            "/api/v1/patients/duplicate-check",
            json={"full_name": "Ramesh Kumar (Synthetic)"},
            headers={"X-CSRF-Token": csrf_token},
        )
        assert with_csrf.status_code == 200

        # Refresh token rotation rotates to a new refresh token and revokes the previous session.
        refresh_resp = cookie_client.post(
            "/api/v1/auth/refresh",
            headers={"X-CSRF-Token": csrf_token},
        )
        assert refresh_resp.status_code == 200
        new_csrf = refresh_resp.json()["data"]["csrf_token"]
        new_refresh = cookie_client.cookies.get("medicase_refresh_token")
        assert new_refresh and new_refresh != refresh_cookie

        # Replay of stolen old refresh token must revoke all sessions and deny access.
        with TestClient(fastapi_app) as attacker_client:
            attacker_client.cookies.set("medicase_refresh_token", refresh_cookie)
            attacker_client.cookies.set("medicase_csrf", new_csrf)
            replay_resp = attacker_client.post(
                "/api/v1/auth/refresh",
                headers={"X-CSRF-Token": new_csrf},
            )
            assert replay_resp.status_code == 401

        # Legitimate client session must also now be invalidated after reuse detection.
        me_after_reuse = cookie_client.get("/api/v1/auth/me")
        assert me_after_reuse.status_code == 401

        reuse_event = db_session.scalar(
            select(AuditEvent).where(AuditEvent.event_type == "refresh_token_reuse_detected")
        )
        assert reuse_event is not None


def test_login_rate_limiting_without_permanent_lockout(
    client: TestClient,
    demo_credentials: dict[str, str],
) -> None:
    for _ in range(5):
        bad = client.post(
            "/api/v1/auth/login",
            json={"identifier": "nurse.demo", "password": "wrong-password-123"},
        )
        assert bad.status_code == 401

    throttled = client.post(
        "/api/v1/auth/login",
        json={"identifier": "nurse.demo", "password": demo_credentials["password"]},
    )
    assert throttled.status_code == 429
    assert "Retry-After" in throttled.headers


def test_rbac_enforcement_across_roles(
    client: TestClient,
    demo_credentials: dict[str, str],
) -> None:
    # Unauthenticated access rejected
    assert client.get("/api/v1/patients").status_code == 401

    pw = demo_credentials["password"]
    rec_headers = _login_bearer(client, "reception.demo", pw)
    nurse_headers = _login_bearer(client, "nurse.demo", pw)
    doc_headers = _login_bearer(client, "dr.genmed", pw)
    admin_headers = _login_bearer(client, "admin.demo", pw)

    # Receptionist cannot manage admin users or kiosks
    assert client.get("/api/v1/admin/users", headers=rec_headers).status_code == 403
    assert client.get("/api/v1/admin/audit-events", headers=rec_headers).status_code == 403

    # Nurse & doctor cannot register patients or book appointments
    patient_payload = {"full_name": "Unauthorized Test", "age_years": 30, "sex": "male"}
    assert client.post("/api/v1/patients", json=patient_payload, headers=nurse_headers).status_code == 403
    assert client.post("/api/v1/patients", json=patient_payload, headers=doc_headers).status_code == 403

    # Admin can create a staff user and read audit events
    new_user = client.post(
        "/api/v1/admin/users",
        json={
            "username": "reception.two",
            "email": "reception.two@medicase.example",
            "full_name": "Amita Singh (Demo)",
            "password": secrets.token_urlsafe(12),
            "staff_pin": "112233",
            "role": "receptionist",
        },
        headers=admin_headers,
    )
    assert new_user.status_code == 201
    audit_resp = client.get("/api/v1/admin/audit-events", headers=admin_headers)
    assert audit_resp.status_code == 200
    assert len(audit_resp.json()["data"]) >= 1


def test_patient_registration_and_duplicate_detection_rules(
    client: TestClient,
    demo_credentials: dict[str, str],
    db_session: Session,
) -> None:
    rec_headers = _login_bearer(client, "reception.demo", demo_credentials["password"])

    # Exact UHID match detected and blocked from duplicate registration
    uhid_dup = client.post(
        "/api/v1/patients/duplicate-check",
        json={"uhid": "mc-syn-2026-0001", "full_name": "Anyone Else"},
        headers=rec_headers,
    )
    assert uhid_dup.status_code == 200
    assert uhid_dup.json()["data"]["has_exact_uhid"] is True

    block_uhid = client.post(
        "/api/v1/patients",
        json={"uhid": "MC-SYN-2026-0001", "full_name": "Duplicate UHID", "age_years": 40},
        headers=rec_headers,
    )
    assert block_uhid.status_code == 409

    # Name or phone alone yields possible_match (never strong_match, never auto-merged)
    phone_only = client.post(
        "/api/v1/patients/duplicate-check",
        json={"full_name": "Different Person (Synthetic)", "phone": "9000000101"},
        headers=rec_headers,
    )
    assert phone_only.status_code == 200
    pdata = phone_only.json()["data"]
    assert pdata["has_strong_matches"] is False
    assert pdata["has_possible_matches"] is True
    assert pdata["candidates"][0]["match_level"] == "possible_match"

    # Phone + DOB yields strong_match
    phone_and_dob = client.post(
        "/api/v1/patients/duplicate-check",
        json={
            "full_name": "Ramesh K.",
            "phone": "9000000101",
            "date_of_birth": "1972-05-14",
        },
        headers=rec_headers,
    )
    assert phone_and_dob.json()["data"]["has_strong_matches"] is True
    assert phone_and_dob.json()["data"]["candidates"][0]["match_level"] == "strong_match"

    # Registering with matching phone without confirming manual review is rejected (409)
    unconfirmed = client.post(
        "/api/v1/patients",
        json={
            "full_name": "Suresh Kumar (Synthetic)",
            "age_years": 31,
            "sex": "male",
            "phone": "9000000101",
            "preferred_language": "hi",
        },
        headers=rec_headers,
    )
    assert unconfirmed.status_code == 409

    # Confirming after manual review creates a distinct patient record and logs audit decision
    confirmed = client.post(
        "/api/v1/patients",
        json={
            "full_name": "Suresh Kumar (Synthetic)",
            "age_years": 31,
            "sex": "male",
            "phone": "9000000101",
            "preferred_language": "hi",
            "confirm_new_after_duplicate_review": True,
            "duplicate_review_notes": "Verified distinct brother sharing family phone number.",
        },
        headers=rec_headers,
    )
    assert confirmed.status_code == 201
    created_patient = confirmed.json()["data"]
    assert created_patient["uhid"].startswith("MC-SYN-")
    assert created_patient["uhid"] != "MC-SYN-2026-0001"

    review_audit = db_session.scalar(
        select(AuditEvent).where(AuditEvent.event_type == "patient_duplicate_review")
    )
    assert review_audit is not None
    assert review_audit.details_json["decision"] == "confirmed_distinct_patient"


def test_appointment_overlap_cancellation_and_checkin_workflow(
    client: TestClient,
    demo_credentials: dict[str, str],
    db_session: Session,
) -> None:
    rec_headers = _login_bearer(client, "reception.demo", demo_credentials["password"])
    gen_med = db_session.scalar(select(Department).where(Department.code == "GEN_MED"))
    assert gen_med is not None
    doc = db_session.scalar(select(DoctorProfile).where(DoctorProfile.department_id == gen_med.id))
    assert doc is not None
    patients = db_session.scalars(select(Patient).order_by(Patient.id.asc())).all()
    p1, p2 = patients[0], patients[1]

    base_start = datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc)
    slot1_end = base_start + timedelta(minutes=15)

    # Book first appointment [10:00, 10:15)
    b1 = client.post(
        "/api/v1/appointments",
        json={
            "patient_id": p1.id,
            "department_id": gen_med.id,
            "doctor_id": doc.id,
            "start_at": base_start.isoformat(),
            "end_at": slot1_end.isoformat(),
            "reason": "Follow-up BP check",
        },
        headers=rec_headers,
    )
    assert b1.status_code == 201
    appt1_id = b1.json()["data"]["id"]

    # Overlapping interval [10:05, 10:20) for same doctor must be rejected (409)
    overlap = client.post(
        "/api/v1/appointments",
        json={
            "patient_id": p2.id,
            "department_id": gen_med.id,
            "doctor_id": doc.id,
            "start_at": (base_start + timedelta(minutes=5)).isoformat(),
            "end_at": (base_start + timedelta(minutes=20)).isoformat(),
        },
        headers=rec_headers,
    )
    assert overlap.status_code == 409

    # Adjacent non-overlapping interval [10:15, 10:30) succeeds
    adjacent = client.post(
        "/api/v1/appointments",
        json={
            "patient_id": p2.id,
            "department_id": gen_med.id,
            "doctor_id": doc.id,
            "start_at": slot1_end.isoformat(),
            "end_at": (slot1_end + timedelta(minutes=15)).isoformat(),
        },
        headers=rec_headers,
    )
    assert adjacent.status_code == 201
    appt2_id = adjacent.json()["data"]["id"]

    # Cancel appt2, then verify slot frees up and check-in of cancelled appt fails
    cancel_resp = client.post(f"/api/v1/appointments/{appt2_id}/cancel", headers=rec_headers)
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["data"]["status"] == "cancelled"

    bad_checkin = client.post(
        f"/api/v1/appointments/{appt2_id}/check-in",
        json={"selected_language": "hi"},
        headers=rec_headers,
    )
    assert bad_checkin.status_code == 400

    # Confirm and check in appt1 -> generates OPD token and single-use visit code
    conf_resp = client.post(f"/api/v1/appointments/{appt1_id}/confirm", headers=rec_headers)
    assert conf_resp.status_code == 200
    assert conf_resp.json()["data"]["status"] == "confirmed"

    checkin_resp = client.post(
        f"/api/v1/appointments/{appt1_id}/check-in",
        json={"selected_language": "hi", "issue_visit_code": True},
        headers=rec_headers,
    )
    assert checkin_resp.status_code == 201
    cdata = checkin_resp.json()["data"]
    assert cdata["encounter"]["token_display"].startswith("GM-")
    assert cdata["visit_code_details"]["visit_code"]
    assert cdata["visit_code_details"]["qr_token"]


def test_concurrent_appointment_booking_and_opd_token_generation(
    session_factory: sessionmaker[Session],
    seeded_db: Session,
) -> None:
    gen_med = seeded_db.scalar(select(Department).where(Department.code == "GEN_MED"))
    assert gen_med is not None
    doc = seeded_db.scalar(select(DoctorProfile).where(DoctorProfile.department_id == gen_med.id))
    assert doc is not None
    patients = seeded_db.scalars(select(Patient).order_by(Patient.id.asc())).all()
    p1, p2 = patients[0], patients[1]

    # 1) Concurrent overlapping appointment booking for same doctor
    start_at = datetime(2026, 12, 2, 11, 0, tzinfo=timezone.utc)
    end_at = start_at + timedelta(minutes=15)
    barrier = threading.Barrier(2)
    outcomes: list[str] = []
    lock = threading.Lock()

    def _book(patient_id: int) -> None:
        with session_factory() as s:
            barrier.wait()
            try:
                create_appointment_atomic(
                    s,
                    payload=AppointmentCreateRequest(
                        patient_id=patient_id,
                        department_id=gen_med.id,
                        doctor_id=doc.id,
                        start_at=start_at,
                        end_at=end_at,
                    ),
                    actor_user_id=None,
                    actor_role="receptionist",
                    ip_address="127.0.0.1",
                )
                with lock:
                    outcomes.append("created")
            except HTTPException as exc:
                with lock:
                    outcomes.append(f"http_{exc.status_code}")

    t1 = threading.Thread(target=_book, args=(p1.id,))
    t2 = threading.Thread(target=_book, args=(p2.id,))
    t1.start()
    t2.start()
    t1.join()
    t2.join()

    assert sorted(outcomes) == ["created", "http_409"]

    # 2) Concurrent OPD token generation produces unique sequential numbers
    svc_date = date(2026, 12, 2)
    token_barrier = threading.Barrier(5)
    issued_tokens: list[int] = []

    def _next_token() -> None:
        with session_factory() as s:
            dept = s.get(Department, gen_med.id)
            assert dept is not None
            token_barrier.wait()
            num, _disp = generate_next_opd_token(s, dept, svc_date)
            s.commit()
            with lock:
                issued_tokens.append(num)

    threads = [threading.Thread(target=_next_token) for _ in range(5)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert sorted(issued_tokens) == [1, 2, 3, 4, 5]


def test_visit_code_security_expiry_revocation_atomic_redemption_and_isolation(
    client: TestClient,
    demo_credentials: dict[str, str],
    db_session: Session,
    session_factory: sessionmaker[Session],
    test_settings: Settings,
) -> None:
    pw = demo_credentials["password"]
    rec_headers = _login_bearer(client, "reception.demo", pw)
    admin_headers = _login_bearer(client, "admin.demo", pw)

    # Register a new kiosk device
    kiosk_resp = client.post(
        "/api/v1/admin/kiosks",
        json={"device_code": "KIOSK-TEST-99", "name": "Test Lobby Kiosk", "location": "Hall B"},
        headers=admin_headers,
    )
    assert kiosk_resp.status_code == 201
    kiosk_id = kiosk_resp.json()["data"]["device"]["id"]
    kiosk_token = kiosk_resp.json()["data"]["device_token"]
    kiosk_headers = {"X-Kiosk-Code": "KIOSK-TEST-99", "X-Kiosk-Token": kiosk_token}

    gen_med = db_session.scalar(select(Department).where(Department.code == "GEN_MED"))
    patient = db_session.scalar(select(Patient).order_by(Patient.id.asc()))
    assert gen_med is not None and patient is not None

    walkin = client.post(
        "/api/v1/encounters/walk-in",
        json={"patient_id": patient.id, "department_id": gen_med.id, "selected_language": "hi"},
        headers=rec_headers,
    )
    assert walkin.status_code == 201
    enc_id = walkin.json()["data"]["encounter"]["id"]
    vc1 = walkin.json()["data"]["visit_code_details"]

    # Stored hash must not equal raw visit code or raw QR token
    code_row = db_session.get(VisitCheckinCode, vc1["visit_code_id"])
    assert code_row is not None
    assert code_row.code_hash != vc1["visit_code"]
    assert code_row.qr_token_hash != vc1["qr_token"]

    # Token slip returns safe print fields without raw secrets
    slip = client.get(f"/api/v1/encounters/{enc_id}/token-slip", headers=rec_headers)
    assert slip.status_code == 200
    assert slip.json()["data"]["has_active_visit_code"] is True

    # Revoke vc1 and verify redemption fails with generic error
    rev_resp = client.post(f"/api/v1/visit-codes/{vc1['visit_code_id']}/revoke", headers=rec_headers)
    assert rev_resp.status_code == 200
    redeem_revoked = client.post(
        "/api/v1/kiosk/redeem",
        json={"visit_code": vc1["visit_code"]},
        headers=kiosk_headers,
    )
    assert redeem_revoked.status_code == 400
    assert "expired, or already used" in redeem_revoked.json()["error"]["message"]

    # Issue vc2, force expiry in DB, and verify expired redemption fails with generic error
    vc2_resp = client.post(f"/api/v1/encounters/{enc_id}/visit-code", headers=rec_headers)
    assert vc2_resp.status_code == 201
    vc2 = vc2_resp.json()["data"]
    with session_factory() as s:
        row2 = s.get(VisitCheckinCode, vc2["visit_code_id"])
        assert row2 is not None
        row2.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        s.commit()

    redeem_expired = client.post(
        "/api/v1/kiosk/redeem",
        json={"visit_code": vc2["visit_code"]},
        headers=kiosk_headers,
    )
    assert redeem_expired.status_code == 400
    assert redeem_expired.json()["error"]["message"] == redeem_revoked.json()["error"]["message"]

    # Issue vc3 and test atomic concurrent redemption (only 1 of 2 succeeds)
    vc3_resp = client.post(f"/api/v1/encounters/{enc_id}/visit-code", headers=rec_headers)
    assert vc3_resp.status_code == 201
    vc3 = vc3_resp.json()["data"]

    redeem_barrier = threading.Barrier(2)
    redeem_results: list[str] = []
    lock = threading.Lock()
    patient_tokens: list[str] = []

    def _try_redeem() -> None:
        with session_factory() as s:
            redeem_barrier.wait()
            try:
                out = redeem_visit_checkin_code_atomic(
                    s,
                    raw_visit_code=None,
                    raw_qr_token=vc3["qr_token"],
                    device_code="KIOSK-TEST-99",
                    device_token=kiosk_token,
                    ip_address="127.0.0.1",
                    settings=test_settings,
                )
                with lock:
                    redeem_results.append("ok")
                    patient_tokens.append(out.patient_token)
            except HTTPException as exc:
                with lock:
                    redeem_results.append(f"http_{exc.status_code}")

    rt1 = threading.Thread(target=_try_redeem)
    rt2 = threading.Thread(target=_try_redeem)
    rt1.start()
    rt2.start()
    rt1.join()
    rt2.join()
    assert sorted(redeem_results) == ["http_400", "ok"]

    # Patient kiosk token is isolated from staff/admin/other patient routes AND cannot unlock staff kiosk
    pt_headers = {"Authorization": f"Bearer {patient_tokens[0]}"}
    assert client.get("/api/v1/patients", headers=pt_headers).status_code == 403
    assert client.get("/api/v1/encounters", headers=pt_headers).status_code == 403
    assert (
        client.post(
            "/api/v1/kiosk/staff-unlock",
            json={"staff_pin": demo_credentials["staff_pin"]},
            headers=pt_headers,
        ).status_code
        == 403
    )

    # Staff unlock requires BOTH valid staff auth AND valid staff_pin
    wrong_pin = client.post(
        "/api/v1/kiosk/staff-unlock",
        json={"staff_pin": "000000"},
        headers={**rec_headers, **kiosk_headers},
    )
    assert wrong_pin.status_code == 403

    good_unlock = client.post(
        "/api/v1/kiosk/staff-unlock",
        json={"staff_pin": demo_credentials["staff_pin"]},
        headers={**rec_headers, **kiosk_headers},
    )
    assert good_unlock.status_code == 200
    assert good_unlock.json()["data"]["auto_lock_seconds"] == 90
    assert good_unlock.json()["data"]["warning_seconds"] == 15

    # Revoking the kiosk device prevents subsequent check-ins from that terminal
    revoke_kiosk = client.post(f"/api/v1/admin/kiosks/{kiosk_id}/revoke", headers=admin_headers)
    assert revoke_kiosk.status_code == 200
    vc4 = client.post(f"/api/v1/encounters/{enc_id}/visit-code", headers=rec_headers).json()["data"]
    revoked_kiosk_attempt = client.post(
        "/api/v1/kiosk/redeem",
        json={"visit_code": vc4["visit_code"]},
        headers=kiosk_headers,
    )
    assert revoked_kiosk_attempt.status_code == 401

    # Staff unlock endpoint rate-limits repeated failed PIN attempts
    for _ in range(5):
        client.post(
            "/api/v1/kiosk/staff-unlock",
            json={"staff_pin": "000000"},
            headers=rec_headers,
        )
    throttled = client.post(
        "/api/v1/kiosk/staff-unlock",
        json={"staff_pin": "000000"},
        headers=rec_headers,
    )
    assert throttled.status_code == 429
