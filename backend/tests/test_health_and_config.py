from backend.app.config import Settings


def test_root_endpoint(client):
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "MediCare" in data["project"]
    assert data["type"] == "Educational Academic Prototype"


def test_health_check(client):
    for path in ("/api/v1/health", "/health"):
        response = client.get(path)
        assert response.status_code == 200
        res = response.json()
        assert res["success"] is True
        assert res["data"]["status"] == "healthy"
        assert res["data"]["version"] == "2.0.0"
        assert res["data"]["database"] == "connected"
        assert "SQLite" in res["data"]["database_engine"]
        assert res["data"]["gemini_service_configured"] is False  # empty key in test


def test_supabase_postgres_url_normalization():
    s1 = Settings(DATABASE_URL="postgres://user:pass@db.supabase.co:5432/postgres")
    assert s1.DATABASE_URL.startswith("postgresql+psycopg://")

    s2 = Settings(DATABASE_URL="postgresql://user:pass@db.supabase.co:5432/postgres")
    assert s2.DATABASE_URL.startswith("postgresql+psycopg://")


def test_integrations_status_disconnected(client):
    response = client.get("/api/v1/integrations/status")
    assert response.status_code == 200
    res = response.json()
    assert res["success"] is True
    statuses = res["data"]
    assert len(statuses) >= 4
    # Ensure every integration honestly claims not connected or not implemented
    for item in statuses:
        assert item["connected"] is False
        assert "Not connected" in item["status"] or "Not implemented" in item["status"] or "Not completed" in item["status"]
