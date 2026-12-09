from backend.app.core.rate_limit import login_rate_limiter


def _login_headers(client, email: str, password: str = "TestDemoPass@2026") -> dict:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['data']['access_token']}"}


def test_analytics_computation(client):
    login_rate_limiter.clear_all()
    assert client.get("/api/v1/analytics/dashboard").status_code == 401
    p_headers = _login_headers(client, "patient1@medicare.demo")
    assert client.get("/api/v1/analytics/dashboard", headers=p_headers).status_code == 403

    doc_headers = _login_headers(client, "dr.sharma@medicare.demo")
    res = client.get("/api/v1/analytics/dashboard", headers=doc_headers)
    assert res.status_code == 200
    analytics = res.json()["data"]

    metrics = analytics["metrics"]
    assert metrics["total_patients"] >= 10
    assert metrics["total_encounters"] >= 10
    assert metrics["completed_interviews"] >= 5
    assert metrics["completion_rate_percentage"] > 0
    assert metrics["average_completion_time_minutes"] >= 0

    assert len(analytics["encounters_by_day"]) > 0
    assert len(analytics["language_distribution"]) >= 1
    assert len(analytics["summary_status_distribution"]) >= 1
    assert len(analytics["red_flag_symptoms_distribution"]) >= 1
    assert "Educational demonstration only" in analytics["educational_disclaimer"]

