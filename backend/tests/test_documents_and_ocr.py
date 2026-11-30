"""Phase 6 tests: document upload validation, private storage, headers, isolation, and OCR provenance."""

import io
from pathlib import Path

from fastapi.testclient import TestClient
from pypdf import PdfWriter
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.auth import AuditEvent
from app.models.document import MedicalDocument
from app.models.hospital import Department
from app.models.patient import Patient


def _login_bearer(client: TestClient, username: str, password: str) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/login",
        json={"identifier": username, "password": password},
    )
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['data']['access_token']}"}


def _create_kiosk_patient(
    client: TestClient,
    rec_headers: dict[str, str],
    patient_id: int,
    dept_id: int,
    *,
    accept_consent: bool = True,
) -> tuple[int, dict[str, str]]:
    walkin = client.post(
        "/api/v1/encounters/walk-in",
        json={"patient_id": patient_id, "department_id": dept_id, "selected_language": "en"},
        headers=rec_headers,
    )
    assert walkin.status_code == 201
    enc_id = walkin.json()["data"]["encounter"]["id"]
    visit_code = walkin.json()["data"]["visit_code_details"]["visit_code"]
    pt_token = client.post("/api/v1/kiosk/redeem", json={"visit_code": visit_code}).json()["data"]["patient_token"]
    pt_headers = {"Authorization": f"Bearer {pt_token}"}
    if accept_consent:
        assert (
            client.post(
                f"/api/v1/intake/encounters/{enc_id}/consent",
                json={"accepted": True, "language": "en"},
                headers=pt_headers,
            ).status_code
            == 200
        )
    return enc_id, pt_headers


def _make_pdf_bytes(num_pages: int) -> bytes:
    writer = PdfWriter()
    for _ in range(num_pages):
        writer.add_blank_page(width=200, height=200)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def test_supported_and_unsupported_document_uploads_and_limits(
    client: TestClient,
    demo_credentials: dict[str, str],
    db_session: Session,
    test_settings: Settings,
) -> None:
    pw = demo_credentials["password"]
    rec_headers = _login_bearer(client, "reception.demo", pw)
    nurse_headers = _login_bearer(client, "nurse.demo", pw)

    gen_med = db_session.scalar(select(Department).where(Department.code == "GEN_MED"))
    patient = db_session.scalar(select(Patient).order_by(Patient.id.asc()))
    assert gen_med is not None and patient is not None

    # Patient without consent cannot upload
    enc_no_consent, pt_no_consent = _create_kiosk_patient(
        client, rec_headers, patient.id, gen_med.id, accept_consent=False
    )
    valid_png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
    no_consent_resp = client.post(
        f"/api/v1/encounters/{enc_no_consent}/documents",
        files={"file": ("lab.png", valid_png, "image/png")},
        data={"document_category": "lab_report"},
        headers=pt_no_consent,
    )
    assert no_consent_resp.status_code == 403

    # With consent accepted, valid PNG, JPEG, and PDF upload cleanly
    enc_id, pt_headers = _create_kiosk_patient(
        client, rec_headers, patient.id, gen_med.id, accept_consent=True
    )

    # Path traversal filename is stripped safely and stored under random filename
    png_resp = client.post(
        f"/api/v1/encounters/{enc_id}/documents",
        files={"file": ("../../etc/rx_scan.png", valid_png, "image/png")},
        data={"document_category": "prescription"},
        headers=pt_headers,
    )
    assert png_resp.status_code == 201
    png_doc = png_resp.json()["data"]
    assert png_doc["original_filename"] == "rx_scan.png"
    assert png_doc["mime_type"] == "image/png"

    db_doc = db_session.get(MedicalDocument, png_doc["id"])
    assert db_doc is not None
    assert db_doc.stored_filename != "rx_scan.png"
    stored_file = Path(test_settings.UPLOAD_DIR) / db_doc.stored_filename
    assert stored_file.is_file()

    # Valid JPEG upload
    valid_jpg = b"\xff\xd8\xff\xe0" + b"\x00" * 64
    jpg_resp = client.post(
        f"/api/v1/encounters/{enc_id}/documents",
        files={"file": ("xray.jpg", valid_jpg, "image/jpeg")},
        data={"document_category": "imaging_report"},
        headers=pt_headers,
    )
    assert jpg_resp.status_code == 201

    # Valid 2-page PDF upload
    pdf_resp = client.post(
        f"/api/v1/encounters/{enc_id}/documents",
        files={"file": ("discharge.pdf", _make_pdf_bytes(2), "application/pdf")},
        data={"document_category": "discharge_summary"},
        headers=pt_headers,
    )
    assert pdf_resp.status_code == 201
    assert pdf_resp.json()["data"]["page_count"] == 2

    # Unsupported / spoofed HTML disguised as PNG is rejected (415)
    spoofed = client.post(
        f"/api/v1/encounters/{enc_id}/documents",
        files={"file": ("evil.png", b"<html><script>alert(1)</script></html>", "image/png")},
        data={"document_category": "other"},
        headers=pt_headers,
    )
    assert spoofed.status_code == 415

    # Mismatched extension vs magic bytes rejected (415)
    mismatched = client.post(
        f"/api/v1/encounters/{enc_id}/documents",
        files={"file": ("fake.pdf", valid_png, "application/pdf")},
        data={"document_category": "other"},
        headers=pt_headers,
    )
    assert mismatched.status_code == 415

    # Empty file rejected (400)
    empty_resp = client.post(
        f"/api/v1/encounters/{enc_id}/documents",
        files={"file": ("empty.png", b"", "image/png")},
        data={"document_category": "other"},
        headers=pt_headers,
    )
    assert empty_resp.status_code == 400

    # Oversized file (> MAX_UPLOAD_SIZE_MB = 10 MB) rejected (413)
    oversized = b"\x89PNG\r\n\x1a\n" + b"A" * (test_settings.max_upload_bytes + 32)
    too_big = client.post(
        f"/api/v1/encounters/{enc_id}/documents",
        files={"file": ("huge.png", oversized, "image/png")},
        data={"document_category": "other"},
        headers=pt_headers,
    )
    assert too_big.status_code == 413

    # PDF exceeding MAX_PDF_PAGES (16 > 15) rejected (400)
    too_many_pages = client.post(
        f"/api/v1/encounters/{enc_id}/documents",
        files={"file": ("long.pdf", _make_pdf_bytes(16), "application/pdf")},
        data={"document_category": "lab_report"},
        headers=pt_headers,
    )
    assert too_many_pages.status_code == 400

    # Chronological patient history accessible to clinical staff (nurse/doctor/admin)
    hist_resp = client.get(f"/api/v1/patients/{patient.id}/documents", headers=nurse_headers)
    assert hist_resp.status_code == 200
    assert len(hist_resp.json()["data"]) == 3


def test_document_isolation_security_headers_and_ocr_provenance(
    client: TestClient,
    demo_credentials: dict[str, str],
    db_session: Session,
) -> None:
    pw = demo_credentials["password"]
    rec_headers = _login_bearer(client, "reception.demo", pw)
    doc_headers = _login_bearer(client, "dr.genmed", pw)

    gen_med = db_session.scalar(select(Department).where(Department.code == "GEN_MED"))
    patients = db_session.scalars(select(Patient).order_by(Patient.id.asc())).all()
    assert gen_med is not None

    enc1_id, pt1_headers = _create_kiosk_patient(client, rec_headers, patients[0].id, gen_med.id)
    _enc2_id, pt2_headers = _create_kiosk_patient(client, rec_headers, patients[1].id, gen_med.id)

    valid_png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
    up = client.post(
        f"/api/v1/encounters/{enc1_id}/documents",
        files={"file": ("cbc.png", valid_png, "image/png")},
        data={"document_category": "lab_report"},
        headers=pt1_headers,
    )
    assert up.status_code == 201
    doc_id = up.json()["data"]["id"]

    # Patient 2 and Receptionist cannot read, download, or edit OCR for Patient 1's document
    assert client.get(f"/api/v1/encounters/{enc1_id}/documents", headers=pt2_headers).status_code == 403
    assert client.get(f"/api/v1/documents/{doc_id}/content", headers=pt2_headers).status_code == 403
    assert client.get(f"/api/v1/documents/{doc_id}/content", headers=rec_headers).status_code == 403

    # Authorized doctor download returns hardened headers
    dl = client.get(f"/api/v1/documents/{doc_id}/content", headers=doc_headers)
    assert dl.status_code == 200
    assert dl.headers["x-content-type-options"] == "nosniff"
    assert "sandbox" in dl.headers["content-security-policy"]

    # Save raw Tesseract.js OCR output, then save manual correction -> raw_ocr_text stays preserved
    raw_save = client.put(
        f"/api/v1/documents/{doc_id}/ocr",
        json={
            "raw_ocr_text": "Hb 11.4 g/dL, WBC 9200 /cumm",
            "extraction_status": "completed",
            "ocr_engine": "tesseract_js",
            "ocr_language": "eng+hin",
            "average_confidence": 87.5,
            "is_manually_corrected": False,
        },
        headers=pt1_headers,
    )
    assert raw_save.status_code == 200
    assert raw_save.json()["data"]["extraction"]["raw_ocr_text"] == "Hb 11.4 g/dL, WBC 9200 /cumm"

    corr_save = client.put(
        f"/api/v1/documents/{doc_id}/ocr",
        json={
            "corrected_text": "Hb 11.8 g/dL, WBC 9200 /cumm",
            "extraction_status": "completed",
            "ocr_engine": "tesseract_js",
            "ocr_language": "eng+hin",
            "is_manually_corrected": True,
        },
        headers=doc_headers,
    )
    assert corr_save.status_code == 200
    ext = corr_save.json()["data"]["extraction"]
    assert ext["raw_ocr_text"] == "Hb 11.4 g/dL, WBC 9200 /cumm"
    assert ext["corrected_text"] == "Hb 11.8 g/dL, WBC 9200 /cumm"
    assert ext["is_manually_corrected"] is True

    ocr_audit = db_session.scalar(
        select(AuditEvent).where(AuditEvent.event_type == "document_ocr_updated")
    )
    assert ocr_audit is not None
