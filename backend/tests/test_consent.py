from backend.app.core.rate_limit import login_rate_limiter


def _login_headers(client, email: str, password: str = "TestDemoPass@2026") -> dict:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['data']['access_token']}"}


def test_consent_lifecycle(client):
    login_rate_limiter.clear_all()
    admin_headers = _login_headers(client, "superadmin@medicare.demo")
    p_res = client.get("/api/v1/patients?page=1&page_size=1", headers=admin_headers)
    patient_id = p_res.json()["data"]["items"][0]["id"]

    # Grant new consent
    consent_payload = {
        "patient_id": patient_id,
        "consent_type": "document_ocr",
        "language": "en",
        "consent_text": "I explicitly consent to uploading and processing test medical documents."
    }
    create_res = client.post("/api/v1/consents", json=consent_payload, headers=admin_headers)
    assert create_res.status_code == 201
    consent_data = create_res.json()["data"]
    assert consent_data["status"] == "granted"
    consent_id = consent_data["id"]

    # Withdraw consent (unauthenticated must be rejected)
    assert (
        client.post(
            f"/api/v1/consents/{consent_id}/withdraw",
            json={"withdrawal_reason": "Unauthorized"},
        ).status_code
        == 401
    )
    withdraw_res = client.post(
        f"/api/v1/consents/{consent_id}/withdraw",
        json={"withdrawal_reason": "Patient requested withdrawal at terminal"},
        headers=admin_headers,
    )
    assert withdraw_res.status_code == 200
    withdrawn = withdraw_res.json()["data"]
    assert withdrawn["status"] == "withdrawn"
    assert withdrawn["withdrawn_at"] is not None
    assert withdrawn["withdrawal_reason"] == "Patient requested withdrawal at terminal"


def test_consent_templates_bilingual(client):
    en_res = client.get("/api/v1/consents/templates/en")
    assert en_res.status_code == 200
    assert "intake_and_history" in en_res.json()["data"]

    hi_res = client.get("/api/v1/consents/templates/hi")
    assert hi_res.status_code == 200
    assert "सहमति" in hi_res.json()["data"]["intake_and_history"]

