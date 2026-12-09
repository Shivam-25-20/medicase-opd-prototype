import io

from backend.app.core.rate_limit import login_rate_limiter


def _login_headers(client, email: str, password: str = "TestDemoPass@2026") -> dict:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['data']['access_token']}"}


def test_document_upload_and_extraction(client):
    login_rate_limiter.clear_all()
    admin_headers = _login_headers(client, "superadmin@medicare.demo")

    p_res = client.get("/api/v1/patients?page=1&page_size=1", headers=admin_headers)
    patient_id = p_res.json()["data"]["items"][0]["id"]
    enc_res = client.post(
        "/api/v1/encounters",
        json={"patient_id": patient_id, "language": "en"},
        headers=admin_headers,
    )
    encounter_id = enc_res.json()["data"]["id"]

    # Upload mock PDF file
    file_bytes = b"%PDF-1.4 simulated pdf test content for intake demonstration"
    files = {"file": ("test_report.pdf", io.BytesIO(file_bytes), "application/pdf")}
    data = {"encounter_id": str(encounter_id), "doc_type": "lab_report"}

    upload_res = client.post("/api/v1/documents/upload", data=data, files=files, headers=admin_headers)
    assert upload_res.status_code == 201
    doc_info = upload_res.json()["data"]
    doc_id = doc_info["id"]
    assert doc_info["doc_type"] == "lab_report"
    assert doc_info["file_size_bytes"] == len(file_bytes)

    # Save extraction
    ext_data = {
        "raw_text": "Fasting Glucose: 98 mg/dL. Normal limits.",
        "confidence": "94.5",
        "edited_by": "patient"
    }
    ext_res = client.post(
        f"/api/v1/documents/{doc_id}/extractions",
        data=ext_data,
        headers=admin_headers,
    )
    assert ext_res.status_code == 200
    ext = ext_res.json()["data"]
    ext_id = ext["id"]
    assert ext["raw_extracted_text"] == ext_data["raw_text"]
    assert ext["is_manually_edited"] is False

    # Edit extraction
    update_res = client.put(
        f"/api/v1/documents/extractions/{ext_id}",
        json={"edited_text": "Fasting Glucose: 98 mg/dL (Verified Normal).", "edited_by": "clinician"},
        headers=admin_headers,
    )
    assert update_res.status_code == 200
    updated_ext = update_res.json()["data"]
    assert updated_ext["is_manually_edited"] is True
    assert updated_ext["edited_by"] == "clinician"
    assert "Verified Normal" in updated_ext["edited_text"]


def test_document_upload_invalid_extension_and_magic_bytes(client):
    login_rate_limiter.clear_all()
    admin_headers = _login_headers(client, "superadmin@medicare.demo")

    p_res = client.get("/api/v1/patients?page=1&page_size=1", headers=admin_headers)
    patient_id = p_res.json()["data"]["items"][0]["id"]
    enc_res = client.post(
        "/api/v1/encounters",
        json={"patient_id": patient_id, "language": "en"},
        headers=admin_headers,
    )
    encounter_id = enc_res.json()["data"]["id"]

    files = {"file": ("malicious.exe", io.BytesIO(b"binary"), "application/octet-stream")}
    data = {"encounter_id": str(encounter_id), "doc_type": "other"}

    upload_res = client.post("/api/v1/documents/upload", data=data, files=files, headers=admin_headers)
    assert upload_res.status_code == 400
    assert "Unsupported file extension" in upload_res.json()["detail"]

    spoofed = {"file": ("fake.pdf", io.BytesIO(b"MZ_NOT_A_REAL_PDF"), "application/pdf")}
    spoof_res = client.post("/api/v1/documents/upload", data=data, files=spoofed, headers=admin_headers)
    assert spoof_res.status_code == 400
    assert "valid PDF signature" in spoof_res.json()["detail"]

