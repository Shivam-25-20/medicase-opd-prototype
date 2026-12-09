from datetime import date, timedelta
import re

from backend.app.core.rate_limit import login_rate_limiter


def _login_headers(client, email: str, password: str = "TestDemoPass@2026") -> dict:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_prescription_lifecycle_immutability_role_guards_and_pdf(client):
    login_rate_limiter.clear_all()
    p1_headers = _login_headers(client, "patient1@medicare.demo")
    p2_headers = _login_headers(client, "patient2@medicare.demo")
    r_headers = _login_headers(client, "reception@medicare.demo")
    sharma_headers = _login_headers(client, "dr.sharma@medicare.demo")
    other_doc_headers = _login_headers(client, "dr.mehta@medicare.demo")

    # Unauthenticated denied
    assert client.get("/api/v1/prescriptions/my").status_code == 401

    doctors = client.get("/api/v1/appointments/doctors").json()["data"]
    sharma_doc = next(d for d in doctors if "Sharma" in d["full_name"])

    visit_day = (date.today() + timedelta(days=7)).isoformat()
    slots = client.get(
        f"/api/v1/appointments/doctors/{sharma_doc['id']}/slots",
        params={"date": visit_day},
    ).json()["data"]
    slot_start = next(s["start_time"] for s in slots if s["is_available"])

    # Book appointment for patient1 with Dr. Sharma
    book_res = client.post(
        "/api/v1/appointments/book",
        json={
            "doctor_id": sharma_doc["id"],
            "date": visit_day,
            "start_time": slot_start,
            "reason": "Persistent cough & fever > 100F",
        },
        headers=p1_headers,
    )
    assert book_res.status_code == 201, book_res.text
    appt_id = book_res.json()["data"]["id"]

    # Cannot draft Rx before consultation is started
    pre_res = client.put(
        f"/api/v1/prescriptions/appointment/{appt_id}",
        json={"diagnosis": "Viral fever", "items": [], "action": "draft"},
        headers=sharma_headers,
    )
    assert pre_res.status_code == 400

    # Doctor starts consultation
    assert client.post(f"/api/v1/consultations/{appt_id}/start", headers=sharma_headers).status_code == 200

    # Wrong doctor cannot draft Rx for this appointment
    assert (
        client.put(
            f"/api/v1/prescriptions/appointment/{appt_id}",
            json={"diagnosis": "Unauthorized", "items": [], "action": "draft"},
            headers=other_doc_headers,
        ).status_code
        == 403
    )

    # Doctor saves draft prescription
    draft_res = client.put(
        f"/api/v1/prescriptions/appointment/{appt_id}",
        json={
            "diagnosis": "Upper respiratory tract infection (Synthetic Demo)",
            "notes": "Rest and steam inhalation.",
            "items": [
                {
                    "medicine_name": "Tab Paracetamol 650mg",
                    "dosage": "1 tablet",
                    "frequency": "SOS if temp > 100°F & chills",
                    "duration": "3 days",
                    "instructions": "After food",
                }
            ],
            "action": "draft",
        },
        headers=sharma_headers,
    )
    assert draft_res.status_code == 200, draft_res.text
    rx_draft = draft_res.json()["data"]
    rx_id = rx_draft["id"]
    assert rx_draft["status"] == "draft"
    assert re.match(r"^RX-\d{4}-\d{6,}$", rx_draft["prescription_number"])

    # Draft Rx is hidden from Patient, Reception, and other Doctors
    assert client.get(f"/api/v1/prescriptions/{rx_id}", headers=p1_headers).status_code == 403
    assert client.get(f"/api/v1/prescriptions/{rx_id}", headers=r_headers).status_code == 403
    assert client.get(f"/api/v1/prescriptions/{rx_id}", headers=other_doc_headers).status_code == 403
    assert client.get(f"/api/v1/prescriptions/{rx_id}/pdf", headers=sharma_headers).status_code == 403

    # Validation: cannot issue without diagnosis or without items
    no_diag = client.put(
        f"/api/v1/prescriptions/appointment/{appt_id}",
        json={
            "diagnosis": "   ",
            "items": [
                {
                    "medicine_name": "Tab Cetirizine 10mg",
                    "dosage": "1 tab",
                    "frequency": "HS",
                    "duration": "5 days",
                }
            ],
            "action": "issue",
        },
        headers=sharma_headers,
    )
    assert no_diag.status_code == 400

    # Doctor officially issues and locks Rx (with special chars '&' and '>' tested for XML escaping in PDF)
    follow_up = (date.today() + timedelta(days=12)).isoformat()
    issue_res = client.put(
        f"/api/v1/prescriptions/appointment/{appt_id}",
        json={
            "diagnosis": "Acute viral URTI & fever > 100°F (Synthetic Demo)",
            "notes": "Hydration & warm saline gargles twice daily.",
            "follow_up_date": follow_up,
            "items": [
                {
                    "medicine_name": "Tab Paracetamol 650mg",
                    "dosage": "1 tablet",
                    "frequency": "TID / SOS if temp > 100°F",
                    "duration": "3 days",
                    "instructions": "Take after meals",
                },
                {
                    "medicine_name": "Tab Levocetirizine 5mg",
                    "dosage": "1 tablet",
                    "frequency": "OD at bedtime",
                    "duration": "5 days",
                    "instructions": "May cause drowsiness",
                },
            ],
            "action": "issue",
        },
        headers=sharma_headers,
    )
    assert issue_res.status_code == 200, issue_res.text
    issued_rx = issue_res.json()["data"]
    assert issued_rx["status"] == "issued"
    assert issued_rx["issued_at"] is not None
    assert len(issued_rx["items"]) == 2

    # Immutability: any attempt to modify issued Rx fails with 409 Conflict
    lock_res = client.put(
        f"/api/v1/prescriptions/appointment/{appt_id}",
        json={
            "diagnosis": "Modified diagnosis attempt",
            "items": [
                {
                    "medicine_name": "Other Drug",
                    "dosage": "1 tab",
                    "frequency": "OD",
                    "duration": "1 day",
                }
            ],
            "action": "draft",
        },
        headers=sharma_headers,
    )
    assert lock_res.status_code == 409

    # Owning patient can list, view JSON, and download valid ReportLab PDF
    my_list = client.get("/api/v1/prescriptions/my", headers=p1_headers)
    assert my_list.status_code == 200
    assert any(r["id"] == rx_id for r in my_list.json()["data"])

    p_pdf = client.get(f"/api/v1/prescriptions/{rx_id}/pdf", headers=p1_headers)
    assert p_pdf.status_code == 200
    assert p_pdf.headers["content-type"].startswith("application/pdf")
    assert p_pdf.content.startswith(b"%PDF-")
    assert len(p_pdf.content) > 1200

    # Reception can view & print issued Rx PDF (for handing printed slip to walk-in patients)
    rec_json = client.get(f"/api/v1/prescriptions/{rx_id}", headers=r_headers)
    assert rec_json.status_code == 200
    rec_pdf = client.get(f"/api/v1/prescriptions/{rx_id}/pdf", headers=r_headers)
    assert rec_pdf.status_code == 200
    assert rec_pdf.content.startswith(b"%PDF-")

    # Other patient denied both JSON and PDF
    assert client.get(f"/api/v1/prescriptions/{rx_id}", headers=p2_headers).status_code == 403
    assert client.get(f"/api/v1/prescriptions/{rx_id}/pdf", headers=p2_headers).status_code == 403
