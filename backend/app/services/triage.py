"""Nurse triage, vital signs recording, and deterministic warning resolution logic."""

from datetime import date

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import CurrentActor
from app.db.base import utc_now
from app.models.auth import User
from app.models.clinical import EncounterVital, RedFlagEvent
from app.models.intake import InterviewAnswer
from app.models.patient import Encounter, EncounterStatusHistory
from app.rules.vital_warnings import evaluate_vital_warning_rules, get_vital_warning_config
from app.schemas.intake import InterviewAnswerOut
from app.schemas.triage import (
    RedFlagEventOut,
    RedFlagResolutionRequest,
    TriageEncounterDetailOut,
    TriageQueueItemOut,
    VitalRecordResultOut,
    VitalSignCreateRequest,
    VitalSignOut,
)
from app.services.audit import record_audit_event


TRIAGE_DISCLAIMER = (
    "Demonstration warning rules only; not validated clinical triage thresholds. "
    "Absence of an alert never confirms that a patient is safe."
)
CLOSED_ENCOUNTER_STATUSES = {"completed", "cancelled", "no_show"}


def _serialize_vital(db: Session, vital: EncounterVital) -> VitalSignOut:
    recorder = db.get(User, vital.recorded_by_user_id)
    return VitalSignOut(
        id=vital.id,
        encounter_id=vital.encounter_id,
        systolic_bp=vital.systolic_bp,
        diastolic_bp=vital.diastolic_bp,
        pulse_bpm=vital.pulse_bpm,
        respiratory_rate=vital.respiratory_rate,
        temperature_c=vital.temperature_c,
        spo2_percent=vital.spo2_percent,
        height_cm=vital.height_cm,
        weight_kg=vital.weight_kg,
        additional_measurements_json=vital.additional_measurements_json,
        nurse_observations=vital.nurse_observations,
        source=vital.source,
        measured_at=vital.measured_at,
        recorded_by_user_id=vital.recorded_by_user_id,
        recorded_by_name=recorder.full_name if recorder else None,
        created_at=vital.created_at,
    )


def _serialize_red_flag(db: Session, ev: RedFlagEvent) -> RedFlagEventOut:
    ack_user = db.get(User, ev.acknowledged_by_user_id) if ev.acknowledged_by_user_id else None
    return RedFlagEventOut(
        id=ev.id,
        encounter_id=ev.encounter_id,
        rule_id=ev.rule_id,
        rule_version=ev.rule_version,
        rule_category=ev.rule_category,
        severity=ev.severity,
        title=ev.title,
        title_hi=ev.title_hi,
        matched_input_json=ev.matched_input_json,
        is_demo_rule=ev.is_demo_rule,
        resolution_state=ev.resolution_state,
        acknowledged_by_user_id=ev.acknowledged_by_user_id,
        acknowledged_by_name=ack_user.full_name if ack_user else None,
        acknowledged_at=ev.acknowledged_at,
        override_reason=ev.override_reason,
        triggered_at=ev.triggered_at,
    )


def list_triage_queue(
    db: Session,
    *,
    department_id: int | None = None,
    service_date: date | None = None,
) -> list[TriageQueueItemOut]:
    """Return active OPD encounters awaiting or completing nurse triage."""
    stmt = (
        select(Encounter)
        .options(joinedload(Encounter.patient), joinedload(Encounter.department))
        .where(Encounter.status.notin_(list(CLOSED_ENCOUNTER_STATUSES)))
    )
    if department_id is not None:
        stmt = stmt.where(Encounter.department_id == department_id)
    if service_date is not None:
        stmt = stmt.where(Encounter.service_date == service_date)

    # Order explicitly escalated first, then FIFO created_at and token_number.
    encounters = db.scalars(
        stmt.order_by(Encounter.is_escalated.desc(), Encounter.created_at.asc(), Encounter.token_number.asc())
    ).all()

    items: list[TriageQueueItemOut] = []
    for enc in encounters:
        active_warnings = db.scalars(
            select(RedFlagEvent.id).where(
                RedFlagEvent.encounter_id == enc.id,
                RedFlagEvent.resolution_state.in_(["active", "escalated"]),
            )
        ).all()
        vitals = db.scalars(select(EncounterVital.id).where(EncounterVital.encounter_id == enc.id)).all()
        items.append(
            TriageQueueItemOut(
                encounter_id=enc.id,
                encounter_code=enc.encounter_code,
                token_display=enc.token_display,
                patient_id=enc.patient_id,
                patient_uhid=enc.patient.uhid,
                patient_name=enc.patient.full_name,
                department_id=enc.department_id,
                department_name=enc.department.name,
                department_name_hi=enc.department.name_hi,
                status=enc.status,
                is_escalated=enc.is_escalated,
                active_warning_count=len(active_warnings),
                vitals_count=len(vitals),
                selected_language=enc.selected_language,
                created_at=enc.created_at,
            )
        )
    return items


def get_triage_encounter_detail(db: Session, encounter_id: int) -> TriageEncounterDetailOut:
    """Fetch complete triage workspace for a specific encounter."""
    enc = db.scalar(
        select(Encounter)
        .options(joinedload(Encounter.patient), joinedload(Encounter.department))
        .where(Encounter.id == encounter_id)
    )
    if enc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Encounter not found.")

    answers = db.scalars(
        select(InterviewAnswer).where(InterviewAnswer.encounter_id == enc.id).order_by(InterviewAnswer.id.asc())
    ).all()
    vitals = db.scalars(
        select(EncounterVital)
        .where(EncounterVital.encounter_id == enc.id)
        .order_by(EncounterVital.measured_at.desc(), EncounterVital.id.desc())
    ).all()
    red_flags = db.scalars(
        select(RedFlagEvent)
        .where(RedFlagEvent.encounter_id == enc.id)
        .order_by(RedFlagEvent.triggered_at.desc(), RedFlagEvent.id.desc())
    ).all()

    return TriageEncounterDetailOut(
        encounter_id=enc.id,
        encounter_code=enc.encounter_code,
        token_display=enc.token_display,
        status=enc.status,
        is_escalated=enc.is_escalated,
        escalated_at=enc.escalated_at,
        patient_id=enc.patient_id,
        patient_uhid=enc.patient.uhid,
        patient_name=enc.patient.full_name,
        age_years=enc.patient.age_years,
        sex=enc.patient.sex,
        department_name=enc.department.name,
        department_name_hi=enc.department.name_hi,
        selected_language=enc.selected_language,
        intake_answers=[InterviewAnswerOut.model_validate(a) for a in answers],
        vitals=[_serialize_vital(db, v) for v in vitals],
        red_flag_events=[_serialize_red_flag(db, rf) for rf in red_flags],
        vital_warning_rules=get_vital_warning_config(db),
        safety_disclaimer=TRIAGE_DISCLAIMER,
    )


def record_encounter_vitals(
    db: Session,
    *,
    encounter_id: int,
    payload: VitalSignCreateRequest,
    actor: CurrentActor,
    ip_address: str,
) -> VitalRecordResultOut:
    """Persist new timestamped vital measurements and evaluate demonstration warning rules."""
    assert actor.user is not None
    enc = db.get(Encounter, encounter_id)
    if enc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Encounter not found.")
    if enc.status in CLOSED_ENCOUNTER_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot record vitals for encounter in status '{enc.status}'.",
        )

    now = utc_now()
    vital = EncounterVital(
        encounter_id=enc.id,
        systolic_bp=payload.systolic_bp,
        diastolic_bp=payload.diastolic_bp,
        pulse_bpm=payload.pulse_bpm,
        respiratory_rate=payload.respiratory_rate,
        temperature_c=payload.temperature_c,
        spo2_percent=payload.spo2_percent,
        height_cm=payload.height_cm,
        weight_kg=payload.weight_kg,
        additional_measurements_json=payload.additional_measurements_json,
        nurse_observations=payload.nurse_observations.strip() if payload.nurse_observations else None,
        source=payload.source,
        measured_at=payload.measured_at or now,
        recorded_by_user_id=actor.user.id,
    )
    db.add(vital)
    db.flush()

    matches = evaluate_vital_warning_rules(db, vital)
    created_events: list[RedFlagEvent] = []
    for match in matches:
        ev = RedFlagEvent(
            encounter_id=enc.id,
            rule_id=match.rule_id,
            rule_version=match.rule_version,
            rule_category="vital_threshold",
            severity=match.severity,
            title=match.title,
            title_hi=match.title_hi,
            matched_input_json=match.matched_input,
            is_demo_rule=True,
            resolution_state="active",
            triggered_at=now,
        )
        db.add(ev)
        created_events.append(ev)
    db.flush()

    # Transition pre-consultation statuses into triage/waiting queue without auto-escalating priority.
    if enc.status in {"registered", "kiosk_in_progress", "intake_completed", "triage_completed"}:
        prev_status = enc.status
        next_status = "waiting_doctor" if payload.ready_for_doctor else "triage_completed"
        if prev_status != next_status:
            enc.status = next_status
            db.add(
                EncounterStatusHistory(
                    encounter_id=enc.id,
                    from_status=prev_status,
                    to_status=next_status,
                    to_department_id=enc.department_id,
                    action="vitals_recorded",
                    notes="Nurse triage vitals recorded.",
                    actor_user_id=actor.user.id,
                    created_at=now,
                )
            )

    record_audit_event(
        db,
        event_type="vitals_recorded",
        actor_user_id=actor.user.id,
        actor_role=actor.role,
        target_type="encounter_vital",
        target_id=str(vital.id),
        encounter_id=enc.id,
        ip_address=ip_address,
        details={
            "source": vital.source,
            "triggered_rule_ids": [ev.rule_id for ev in created_events],
        },
    )
    if created_events:
        record_audit_event(
            db,
            event_type="red_flag_triggered",
            actor_user_id=actor.user.id,
            actor_role=actor.role,
            target_type="encounter",
            target_id=str(enc.id),
            encounter_id=enc.id,
            ip_address=ip_address,
            details={"rule_ids": [ev.rule_id for ev in created_events]},
        )

    db.commit()
    db.refresh(vital)
    for ev in created_events:
        db.refresh(ev)

    return VitalRecordResultOut(
        vital=_serialize_vital(db, vital),
        triggered_warnings=[_serialize_red_flag(db, ev) for ev in created_events],
        encounter_status=enc.status,
    )


def resolve_red_flag_event(
    db: Session,
    *,
    event_id: int,
    payload: RedFlagResolutionRequest,
    actor: CurrentActor,
    ip_address: str,
) -> RedFlagEventOut:
    """Allow authorized clinical staff to acknowledge, escalate, or override a warning event."""
    assert actor.user is not None
    ev = db.get(RedFlagEvent, event_id)
    if ev is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Warning event not found.")

    enc = db.get(Encounter, ev.encounter_id)
    if enc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Encounter not found.")

    now = utc_now()
    state_map = {
        "acknowledge": "acknowledged",
        "escalate": "escalated",
        "override": "overridden",
    }
    prev_state = ev.resolution_state
    ev.resolution_state = state_map[payload.action]
    ev.acknowledged_by_user_id = actor.user.id
    ev.acknowledged_at = now

    if payload.action == "override":
        ev.override_reason = payload.override_reason.strip() if payload.override_reason else None
    elif payload.notes:
        ev.override_reason = payload.notes.strip()

    if payload.action == "escalate":
        enc.is_escalated = True
        enc.escalated_at = now
        enc.escalated_by_user_id = actor.user.id
        db.add(
            EncounterStatusHistory(
                encounter_id=enc.id,
                from_status=enc.status,
                to_status=enc.status,
                to_department_id=enc.department_id,
                action="warning_escalated",
                notes=f"Staff escalated warning {ev.rule_id}: {payload.notes or 'Clinical review requested.'}",
                actor_user_id=actor.user.id,
                created_at=now,
            )
        )

    audit_event_map = {
        "acknowledge": "red_flag_acknowledged",
        "escalate": "red_flag_escalated",
        "override": "red_flag_overridden",
    }
    record_audit_event(
        db,
        event_type=audit_event_map[payload.action],
        actor_user_id=actor.user.id,
        actor_role=actor.role,
        target_type="red_flag_event",
        target_id=str(ev.id),
        encounter_id=enc.id,
        ip_address=ip_address,
        details={
            "rule_id": ev.rule_id,
            "from_state": prev_state,
            "to_state": ev.resolution_state,
            "override_reason": ev.override_reason,
        },
    )
    db.commit()
    db.refresh(ev)
    return _serialize_red_flag(db, ev)
