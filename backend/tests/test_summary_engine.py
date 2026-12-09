from backend.app.core.rate_limit import login_rate_limiter


def _login_headers(client, email: str, password: str = "TestDemoPass@2026") -> dict:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['data']['access_token']}"}


def test_summary_generation_and_fallback(client):
    login_rate_limiter.clear_all()
    admin_headers = _login_headers(client, "superadmin@medicare.demo")

    # Unauthenticated review must fail 401
    assert (
        client.post(
            "/api/v1/summaries/encounters/1/review",
            json={"action": "review", "reviewed_by": "Anon"},
        ).status_code
        == 401
    )

    # Retrieve first seeded encounter
    enc_res = client.get("/api/v1/encounters?page=1&page_size=1", headers=admin_headers)
    enc = enc_res.json()["data"]["items"][0]
    encounter_id = enc["id"]
    patient_id = enc["patient_id"]

    # Ensure patient has an active granted consent
    consent_payload = {
        "patient_id": patient_id,
        "encounter_id": encounter_id,
        "consent_type": "intake_and_history",
        "language": "en",
        "consent_text": "I consent to clinical summary generation."
    }
    client.post("/api/v1/consents", json=consent_payload, headers=admin_headers)

    # Generate summary (With empty GEMINI_API_KEY, should use deterministic demo fallback cleanly)
    gen_res = client.post(
        f"/api/v1/summaries/encounters/{encounter_id}/generate?force=true",
        headers=admin_headers,
    )
    assert gen_res.status_code == 200
    summary = gen_res.json()["data"]
    assert summary["generation_source"] == "deterministic_demo_fallback"
    assert summary["status"] == "draft"
    assert summary["reviewed_by"] is None
    assert summary["reviewed_at"] is None

    data = summary["structured_data"]
    assert "chief_complaint" in data
    assert data["chief_complaint"]["provenance"] == "Patient-reported"
    assert "EDUCATIONAL ACADEMIC DEMONSTRATION" in data["educational_disclaimer"]

    # Doctor review
    rev_payload = {
        "action": "review",
        "reviewed_by": "Dr. Test Reviewer",
        "clinician_notes": "Reviewed and verified against clinical findings."
    }
    rev_res = client.post(
        f"/api/v1/summaries/encounters/{encounter_id}/review",
        json=rev_payload,
        headers=admin_headers,
    )
    assert rev_res.status_code == 200
    reviewed_summary = rev_res.json()["data"]
    assert reviewed_summary["status"] == "reviewed"
    assert reviewed_summary["reviewed_by"] == "Dr. Test Reviewer"
    assert len(reviewed_summary["revisions"]) >= 2

    # Regenerating draft must clear stale doctor signature/timestamp
    regen_res = client.post(
        f"/api/v1/summaries/encounters/{encounter_id}/generate?force=true",
        headers=admin_headers,
    )
    assert regen_res.status_code == 200
    regen_sum = regen_res.json()["data"]
    assert regen_sum["status"] == "draft"
    assert regen_sum["reviewed_by"] is None
    assert regen_sum["reviewed_at"] is None
    assert regen_sum["revisions"][-1]["previous_status"] == "reviewed"


def test_summary_generation_blocks_without_consent(client):
    login_rate_limiter.clear_all()
    admin_headers = _login_headers(client, "superadmin@medicare.demo")

    # Register a new patient and encounter without granting consent
    new_patient = {
        "full_name": "Consentless Patient",
        "age": 40,
        "gender": "Male",
        "preferred_language": "en"
    }
    p_res = client.post("/api/v1/patients", json=new_patient, headers=admin_headers)
    patient_id = p_res.json()["data"]["id"]

    enc_res = client.post(
        "/api/v1/encounters",
        json={"patient_id": patient_id, "language": "en"},
        headers=admin_headers,
    )
    encounter_id = enc_res.json()["data"]["id"]

    # Generation should be blocked with 403 Forbidden
    gen_res = client.post(f"/api/v1/summaries/encounters/{encounter_id}/generate", headers=admin_headers)
    assert gen_res.status_code == 403
    assert "without explicit active patient consent" in gen_res.json()["detail"]
