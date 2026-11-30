"""Phase 5 tests: nurse triage, vitals recording, demonstration warning rules, and escalation."""

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.auth import AuditEvent
from app.models.clinical import EncounterVital, RedFlagEvent
from app.models.hospital import Department
from app.models.patient import EncounterStatusHistory, Patient


def _login_bearer(client: TestClient, username: str, password: str) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/login",
        json={"identifier": username, "password": password},
    )
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['data']['access_token']}"}


def _create_walkin(client: TestClient, rec_headers: dict[str, str], patient_id: int, dept_id: int) -> int:
    resp = client.post(
        "/api/v1/encounters/walk-in",
        json={"patient_id": patient_id, "department_id": dept_id, "selected_language": "en"},
        headers=rec_headers,
    )
    assert resp.status_code == 201
    return resp.json()["data"]["encounter"]["id"]


def test_triage_rbac_and_vital_validation(
    client: TestClient,
    demo_credentials: dict[str, str],
    db_session: Session,
) -> None:
    pw = demo_credentials["password"]
    rec_headers = _login_bearer(client, "reception.demo", pw)
    nurse_headers = _login_bearer(client, "nurse.demo", pw)

    gen_med = db_session.scalar(select(Department).where(Department.code == "GEN_MED"))
    patient = db_session.scalar(select(Patient).order_by(Patient.id.asc()))
    assert gen_med is not None and patient is not None
    enc_id = _create_walkin(client, rec_headers, patient.id, gen_med.id)

    # Receptionist cannot view triage queue or record vitals
    assert client.get("/api/v1/triage/queue", headers=rec_headers).status_code == 403
    assert (
        client.post(
            f"/api/v1/triage/encounters/{enc_id}/vitals",
            json={"pulse_bpm": 80},
            headers=rec_headers,
        ).status_code
        == 403
    )

    # Empty vitals or diastolic >= systolic rejected (422)
    assert (
        client.post(f"/api/v1/triage/encounters/{enc_id}/vitals", json={}, headers=nurse_headers).status_code == 422
    )
    assert (
        client.post(
            f"/api/v1/triage/encounters/{enc_id}/vitals",
            json={"systolic_bp": 110, "diastolic_bp": 120},
            headers=nurse_headers,
        ).status_code
        == 422
    )

    # Nurse cannot edit admin vital rule config
    assert (
        client.put(
            "/api/v1/admin/rules/vital-warnings",
            json={"rule_version": "v2", "rules": []},
            headers=nurse_headers,
        ).status_code
        == 403
    )


def test_deterministic_vital_warning_rules_and_non_fabrication(
    client: TestClient,
    demo_credentials: dict[str, str],
    db_session: Session,
) -> None:
    pw = demo_credentials["password"]
    rec_headers = _login_bearer(client, "reception.demo", pw)
    nurse_headers = _login_bearer(client, "nurse.demo", pw)

    gen_med = db_session.scalar(select(Department).where(Department.code == "GEN_MED"))
    patient = db_session.scalar(select(Patient).order_by(Patient.id.asc()))
    assert gen_med is not None and patient is not None
    enc_id = _create_walkin(client, rec_headers, patient.id, gen_med.id)

    # Normal measurement (only pulse & BP recorded; SpO2/temp omitted and must remain null)
    normal_resp = client.post(
        f"/api/v1/triage/encounters/{enc_id}/vitals",
        json={
            "systolic_bp": 122,
            "diastolic_bp": 78,
            "pulse_bpm": 82,
            "nurse_observations": "Calm and alert during intake.",
        },
        headers=nurse_headers,
    )
    assert normal_resp.status_code == 201
    ndata = normal_resp.json()["data"]
    assert ndata["triggered_warnings"] == []
    assert ndata["vital"]["spo2_percent"] is None
    assert ndata["vital"]["temperature_c"] is None
    assert "Absence of an alert does not mean the patient is safe" in ndata["safety_note"]
    assert ndata["encounter_status"] == "waiting_doctor"

    # Trigger low SpO2 (<92), high SBP (>180), high pulse (>130), and high temp (>=39.5)
    high_risk_resp = client.post(
        f"/api/v1/triage/encounters/{enc_id}/vitals",
        json={
            "systolic_bp": 192,
            "diastolic_bp": 106,
            "pulse_bpm": 138,
            "temperature_c": 39.8,
            "spo2_percent": 89,
        },
        headers=nurse_headers,
    )
    assert high_risk_resp.status_code == 201
    warnings = high_risk_resp.json()["data"]["triggered_warnings"]
    triggered_ids = {w["rule_id"] for w in warnings}
    assert triggered_ids == {"DEMO_LOW_SPO2", "DEMO_HIGH_SBP", "DEMO_HIGH_PULSE", "DEMO_HIGH_TEMP"}
    assert all(w["is_demo_rule"] is True for w in warnings)

    # Also test low SBP (<90)
    low_bp_resp = client.post(
        f"/api/v1/triage/encounters/{enc_id}/vitals",
        json={"systolic_bp": 84, "diastolic_bp": 54},
        headers=nurse_headers,
    )
    assert low_bp_resp.status_code == 201
    low_bp_ids = {w["rule_id"] for w in low_bp_resp.json()["data"]["triggered_warnings"]}
    assert "DEMO_LOW_SBP" in low_bp_ids

    # Historical vitals are preserved (3 rows total)
    stored_vitals = db_session.scalars(
        select(EncounterVital).where(EncounterVital.encounter_id == enc_id)
    ).all()
    assert len(stored_vitals) == 3


def test_warning_acknowledgement_override_escalation_and_queue_order(
    client: TestClient,
    demo_credentials: dict[str, str],
    db_session: Session,
) -> None:
    pw = demo_credentials["password"]
    rec_headers = _login_bearer(client, "reception.demo", pw)
    nurse_headers = _login_bearer(client, "nurse.demo", pw)
    admin_headers = _login_bearer(client, "admin.demo", pw)

    gen_med = db_session.scalar(select(Department).where(Department.code == "GEN_MED"))
    patients = db_session.scalars(select(Patient).order_by(Patient.id.asc())).all()
    assert gen_med is not None

    enc1_id = _create_walkin(client, rec_headers, patients[0].id, gen_med.id)
    enc2_id = _create_walkin(client, rec_headers, patients[1].id, gen_med.id)

    # Record high-temp warning on enc2; unreviewed warning must NOT auto-escalate queue order
    v_resp = client.post(
        f"/api/v1/triage/encounters/{enc2_id}/vitals",
        json={"temperature_c": 39.7, "spo2_percent": 90},
        headers=nurse_headers,
    )
    assert v_resp.status_code == 201
    warnings = v_resp.json()["data"]["triggered_warnings"]
    assert len(warnings) == 2

    queue_before = client.get("/api/v1/triage/queue", headers=nurse_headers).json()["data"]
    assert [item["encounter_id"] for item in queue_before[:2]] == [enc1_id, enc2_id]
    assert queue_before[1]["is_escalated"] is False

    # Override without reason fails (422)
    w_temp_id = next(w["id"] for w in warnings if w["rule_id"] == "DEMO_HIGH_TEMP")
    w_spo2_id = next(w["id"] for w in warnings if w["rule_id"] == "DEMO_LOW_SPO2")

    bad_override = client.post(
        f"/api/v1/triage/red-flags/{w_temp_id}/resolve",
        json={"action": "override"},
        headers=nurse_headers,
    )
    assert bad_override.status_code == 422

    # Valid override records reason & actor
    good_override = client.post(
        f"/api/v1/triage/red-flags/{w_temp_id}/resolve",
        json={"action": "override", "override_reason": "Repeat oral thermometer check was 37.8C."},
        headers=nurse_headers,
    )
    assert good_override.status_code == 200
    assert good_override.json()["data"]["resolution_state"] == "overridden"
    assert "37.8C" in good_override.json()["data"]["override_reason"]

    # Acknowledge then escalate SpO2 warning -> promotes enc2 ahead of enc1 in triage queue
    ack_resp = client.post(
        f"/api/v1/triage/red-flags/{w_spo2_id}/resolve",
        json={"action": "acknowledge", "notes": "Probe repositioned; still 90%."},
        headers=nurse_headers,
    )
    assert ack_resp.status_code == 200
    assert ack_resp.json()["data"]["resolution_state"] == "acknowledged"

    esc_resp = client.post(
        f"/api/v1/triage/red-flags/{w_spo2_id}/resolve",
        json={"action": "escalate", "notes": "Escalating for priority physician review."},
        headers=nurse_headers,
    )
    assert esc_resp.status_code == 200
    assert esc_resp.json()["data"]["resolution_state"] == "escalated"

    queue_after = client.get("/api/v1/triage/queue", headers=nurse_headers).json()["data"]
    assert queue_after[0]["encounter_id"] == enc2_id
    assert queue_after[0]["is_escalated"] is True

    # Verify history and audit events preserved
    esc_history = db_session.scalar(
        select(EncounterStatusHistory).where(
            EncounterStatusHistory.encounter_id == enc2_id,
            EncounterStatusHistory.action == "warning_escalated",
        )
    )
    assert esc_history is not None

    audit_types = {
        ev.event_type
        for ev in db_session.scalars(select(AuditEvent).where(AuditEvent.encounter_id == enc2_id)).all()
    }
    assert {"vitals_recorded", "red_flag_triggered", "red_flag_overridden", "red_flag_acknowledged", "red_flag_escalated"}.issubset(audit_types)

    # Admin can configure vital warning rules
    update_rules = client.put(
        "/api/v1/admin/rules/vital-warnings",
        json={
            "rule_version": "demo-vitals-v2",
            "rules": [
                {
                    "rule_id": "DEMO_LOW_SPO2",
                    "metric": "spo2_percent",
                    "operator": "<",
                    "threshold": 94,
                    "unit": "%",
                    "severity": "high",
                    "title": "SpO2 below 94% (Custom Demo Rule)",
                }
            ],
        },
        headers=admin_headers,
    )
    assert update_rules.status_code == 200
    assert update_rules.json()["data"]["rule_version"] == "demo-vitals-v2"
