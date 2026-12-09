from backend.app.core.rate_limit import login_rate_limiter


def _login_headers(client, email: str, password: str = "TestDemoPass@2026") -> dict:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['data']['access_token']}"}


def test_create_and_retrieve_patient(client):
    login_rate_limiter.clear_all()
    assert client.get("/api/v1/patients").status_code == 401
    admin_headers = _login_headers(client, "superadmin@medicare.demo")

    new_patient = {
        "full_name": "Test Synthetic Patient",
        "age": 35,
        "gender": "Female",
        "preferred_language": "hi",
        "contact_phone": "99999-12345",
        "emergency_contact_name": "Kin Contact",
        "emergency_contact_phone": "99999-54321",
        "is_synthetic": True
    }
    response = client.post("/api/v1/patients", json=new_patient, headers=admin_headers)
    assert response.status_code == 201
    created = response.json()["data"]
    assert created["full_name"] == "Test Synthetic Patient"
    assert created["patient_ref"].startswith("SYN-P-")
    patient_id = created["id"]

    # Retrieve patient by ID
    get_res = client.get(f"/api/v1/patients/{patient_id}", headers=admin_headers)
    assert get_res.status_code == 200
    assert get_res.json()["data"]["patient_ref"] == created["patient_ref"]


def test_invalid_patient_age_rejected(client):
    login_rate_limiter.clear_all()
    admin_headers = _login_headers(client, "superadmin@medicare.demo")
    bad_patient = {
        "full_name": "Bad Age Patient",
        "age": 150,  # exceeds maximum 125
        "gender": "Male",
        "preferred_language": "en"
    }
    response = client.post("/api/v1/patients", json=bad_patient, headers=admin_headers)
    assert response.status_code == 422


def test_create_encounter_and_completion(client):
    login_rate_limiter.clear_all()
    admin_headers = _login_headers(client, "superadmin@medicare.demo")

    # Retrieve first seeded patient
    p_res = client.get("/api/v1/patients?page=1&page_size=1", headers=admin_headers)
    patient_id = p_res.json()["data"]["items"][0]["id"]

    enc_data = {
        "patient_id": patient_id,
        "language": "en"
    }
    response = client.post("/api/v1/encounters", json=enc_data, headers=admin_headers)
    assert response.status_code == 201
    enc = response.json()["data"]
    assert enc["encounter_ref"].startswith("ENC-")
    assert enc["status"] == "in_progress"
    encounter_id = enc["id"]

    # Complete encounter
    comp_res = client.post(f"/api/v1/encounters/{encounter_id}/complete", headers=admin_headers)
    assert comp_res.status_code == 200
    completed_enc = comp_res.json()["data"]
    assert completed_enc["status"] == "completed"
    assert completed_enc["duration_seconds"] is not None
    assert completed_enc["completed_at"] is not None

