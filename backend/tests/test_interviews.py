from backend.app.core.rate_limit import login_rate_limiter


def _login_headers(client, email: str, password: str = "TestDemoPass@2026") -> dict:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['data']['access_token']}"}


def test_general_opd_interview_flow_retrieval(client):
    res = client.get("/api/v1/interviews/flow?language=en")
    assert res.status_code == 200
    sections = res.json()["data"]
    section_ids = [s["id"] for s in sections]
    assert "chief_complaint" in section_ids
    assert "past_medical" in section_ids
    assert "medications_and_allergies" in section_ids
    assert "review_of_systems" in section_ids
    assert "ayurvedic" not in section_ids

    cc_main = next(q for q in sections[0]["questions"] if q["id"] == "cc_main")
    assert cc_main["type"] == "multiselect_and_text"


def test_submit_answers_and_retrieve(client):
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

    batch_payload = {
        "encounter_id": encounter_id,
        "answers": [
            {
                "section": "chief_complaint",
                "question_id": "cc_main",
                "question_text_en": "Primary symptom",
                "question_text_hi": "मुख्य लक्षण",
                "answer_value": "Mild joint pain",
                "input_method": "touch_choice"
            },
            {
                "section": "chief_complaint",
                "question_id": "cc_location",
                "question_text_en": "Symptom location",
                "question_text_hi": "लक्षण का स्थान",
                "answer_value": "Left knee joint",
                "input_method": "text_typed"
            }
        ]
    }
    submit_res = client.post("/api/v1/interviews/answers", json=batch_payload, headers=admin_headers)
    assert submit_res.status_code == 201
    assert submit_res.json()["data"]["saved_count"] == 2

    # Retrieve answers
    get_res = client.get(f"/api/v1/interviews/encounters/{encounter_id}/answers", headers=admin_headers)
    assert get_res.status_code == 200
    ans_list = get_res.json()["data"]
    assert len(ans_list) == 2

    # Cleared optional question IDs remove deleted responses from DB
    clear_res = client.post(
        "/api/v1/interviews/answers",
        json={
            "encounter_id": encounter_id,
            "answers": [batch_payload["answers"][0]],
            "cleared_question_ids": ["cc_location"],
        },
        headers=admin_headers,
    )
    assert clear_res.status_code == 201
    ans_after = client.get(
        f"/api/v1/interviews/encounters/{encounter_id}/answers",
        headers=admin_headers,
    ).json()["data"]
    assert len(ans_after) == 1
    assert ans_after[0]["question_id"] == "cc_main"
