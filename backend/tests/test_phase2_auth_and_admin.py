from backend.app.core.rate_limit import login_rate_limiter
from backend.app.models.user import DoctorProfile, User


def _login_headers(client, email: str, password: str = "TestDemoPass@2026") -> dict:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_four_role_logins_and_me(client):
    login_rate_limiter.clear_all()
    expected = [
        ("patient1@medicare.demo", "patient"),
        ("dr.sharma@medicare.demo", "doctor"),
        ("reception@medicare.demo", "reception"),
        ("superadmin@medicare.demo", "superadmin"),
    ]
    for email, expected_role in expected:
        headers = _login_headers(client, email)
        me = client.get("/api/v1/auth/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["data"]["role"] == expected_role


def test_unauthenticated_and_role_isolation(client):
    login_rate_limiter.clear_all()
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/admin/overview").status_code == 401

    for non_admin_email in [
        "patient1@medicare.demo",
        "dr.sharma@medicare.demo",
        "reception@medicare.demo",
    ]:
        headers = _login_headers(client, non_admin_email)
        assert client.get("/api/v1/admin/overview", headers=headers).status_code == 403
        assert client.post(
            "/api/v1/admin/receptionists",
            json={"email": "bad@demo.local", "full_name": "Bad", "password": "Password@123"},
            headers=headers,
        ).status_code == 403


def test_patient_and_doctor_registration_plus_superadmin_approval(client, db_session):
    login_rate_limiter.clear_all()

    # Patient self-registration returns active token immediately
    p_res = client.post(
        "/api/v1/auth/register/patient",
        json={
            "email": "new.patient.test@medicare.demo",
            "password": "StrongPassword@123",
            "full_name": "Priya Test Register",
            "age": 29,
            "gender": "Female",
            "preferred_language": "en",
        },
    )
    assert p_res.status_code == 201
    p_data = p_res.json()["data"]
    assert p_data["user"]["role"] == "patient"
    assert p_data["user"]["patient_profile"]["patient_ref"].startswith("SYN-P-")

    # Doctor registration starts pending SuperAdmin approval
    specs = client.get("/api/v1/auth/specialties").json()["data"]
    spec_id = specs[0]["id"]
    d_res = client.post(
        "/api/v1/auth/register/doctor",
        json={
            "email": "new.doctor.test@medicare.demo",
            "password": "StrongPassword@123",
            "full_name": "Dr. Suresh Iyer",
            "specialty_id": spec_id,
            "qualification": "MBBS, MD",
            "license_number": "DEMO-MCI-88441",
            "experience_years": 7,
            "fees": 550,
            "room_number": "OPD-302",
        },
    )
    assert d_res.status_code == 201
    doc_out = d_res.json()["data"]
    assert doc_out["doctor_profile"]["is_approved"] is False
    doc_profile_id = doc_out["doctor_profile"]["id"]

    # SuperAdmin logs in and approves doctor
    admin_headers = _login_headers(client, "superadmin@medicare.demo")
    app_res = client.post(f"/api/v1/admin/doctors/{doc_profile_id}/approve", headers=admin_headers)
    assert app_res.status_code == 200
    assert app_res.json()["data"]["is_approved"] is True

    # Verify DB reflects approval
    dp = db_session.query(DoctorProfile).filter(DoctorProfile.id == doc_profile_id).first()
    assert dp.is_approved is True


def test_superadmin_creates_receptionist_and_password_change(client):
    login_rate_limiter.clear_all()
    admin_headers = _login_headers(client, "superadmin@medicare.demo")

    create_res = client.post(
        "/api/v1/admin/receptionists",
        json={
            "email": "desk2@medicare.demo",
            "full_name": "Kiran Reception Desk",
            "password": "TempDeskPassword@1",
            "must_change_password": True,
        },
        headers=admin_headers,
    )
    assert create_res.status_code == 201
    rec_row = create_res.json()["data"]
    assert rec_row["role"] == "reception"
    assert rec_row["must_change_password"] is True

    # Receptionist signs in and updates password
    rec_headers = _login_headers(client, "desk2@medicare.demo", "TempDeskPassword@1")
    pw_res = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "TempDeskPassword@1", "new_password": "NewDeskPassword@99"},
        headers=rec_headers,
    )
    assert pw_res.status_code == 200
    assert pw_res.json()["data"]["must_change_password"] is False


def test_superadmin_user_blocking_and_self_protection(client, db_session):
    login_rate_limiter.clear_all()
    admin_headers = _login_headers(client, "superadmin@medicare.demo")
    admin_user = db_session.query(User).filter(User.email == "superadmin@medicare.demo").first()

    # Cannot block or delete self
    assert client.post(f"/api/v1/admin/users/{admin_user.id}/toggle-active", headers=admin_headers).status_code == 400
    assert client.delete(f"/api/v1/admin/users/{admin_user.id}", headers=admin_headers).status_code == 400

    # Block patient2
    p2 = db_session.query(User).filter(User.email == "patient2@medicare.demo").first()
    blk_res = client.post(f"/api/v1/admin/users/{p2.id}/toggle-active", headers=admin_headers)
    assert blk_res.status_code == 200
    assert blk_res.json()["data"]["is_active"] is False

    # Blocked user login rejected with 403
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "patient2@medicare.demo", "password": "TestDemoPass@2026"},
    )
    assert login_res.status_code == 403

    # Unblock so other tests aren't affected
    unblk_res = client.post(f"/api/v1/admin/users/{p2.id}/toggle-active", headers=admin_headers)
    assert unblk_res.status_code == 200
    assert unblk_res.json()["data"]["is_active"] is True


def test_login_bruteforce_rate_limiting(client):
    login_rate_limiter.clear_all()
    for _ in range(5):
        res = client.post(
            "/api/v1/auth/login",
            json={"email": "patient3@medicare.demo", "password": "WrongPassword!"},
        )
        assert res.status_code == 401

    locked = client.post(
        "/api/v1/auth/login",
        json={"email": "patient3@medicare.demo", "password": "TestDemoPass@2026"},
    )
    assert locked.status_code == 429
    login_rate_limiter.clear_all()
