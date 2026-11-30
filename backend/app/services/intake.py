"""Business logic for patient consent, bilingual intake persistence, and emergency warnings."""

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import CurrentActor
from app.db.base import utc_now
from app.models.clinical import AllergenCatalog, Allergy, RedFlagEvent
from app.models.hospital import Department
from app.models.intake import IntakeTemplate, IntakeTemplateVersion, InterviewAnswer
from app.models.kiosk import Consent
from app.models.patient import Encounter, EncounterStatusHistory
from app.rules.emergency_symptoms import EMERGENCY_RULE_VERSION, evaluate_emergency_symptom_rules
from app.schemas.intake import (
    ConsentOut,
    ConsentRequest,
    EmergencyNoticePayload,
    EmergencyWarningOut,
    InterviewAnswerInput,
    InterviewAnswerOut,
    PatientEncounterStatusOut,
    PatientIntakeWorkspaceOut,
)
from app.services.audit import record_audit_event


EMERGENCY_DISCLAIMER_EN = (
    "MediCase is an academic prototype and is NOT an emergency service. "
    "If you have severe symptoms (chest pain, trouble breathing, sudden weakness), "
    "seek immediate in-person emergency assessment or alert the hospital emergency desk right away."
)
EMERGENCY_DISCLAIMER_HI = (
    "मेडीकेस (MediCase) एक शैक्षणिक प्रोटोटाइप है और यह आपातकालीन सेवा नहीं है। "
    "यदि आपको गंभीर लक्षण (सीने में दर्द, सांस लेने में कठिनाई, अचानक कमजोरी) हैं, "
    "तो कृपया तुरंत अस्पताल के आपातकालीन कक्ष या रिसेप्शन डेस्क पर संपर्क करें।"
)

PATIENT_EDITABLE_STATUSES = {"registered", "kiosk_in_progress", "intake_completed"}
REQUIRED_INTAKE_KEYS = ("chief_complaint", "onset", "duration")

ALLERGY_CHIP_TO_CATALOG_CODE = {
    "penicillin": ("ALLERGEN_PENICILLIN", "Penicillin / Antibiotics"),
    "painkillers": ("ALLERGEN_NSAID", "Painkillers (NSAIDs)"),
    "sulfa": ("ALLERGEN_SULFA", "Sulfa drugs"),
}


def load_encounter_with_access_check(
    db: Session,
    *,
    encounter_id: int,
    actor: CurrentActor,
) -> Encounter:
    """Ensure patient kiosk actors can access ONLY their own encounter; staff can access authorized encounters."""
    encounter = db.scalar(
        select(Encounter)
        .options(joinedload(Encounter.department), joinedload(Encounter.doctor))
        .where(Encounter.id == encounter_id)
    )
    if encounter is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Encounter not found.")

    if actor.role == "patient":
        if actor.encounter_id != encounter.id or actor.patient_id != encounter.patient_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Patients may access only their own active encounter.",
            )
    elif actor.role not in {"receptionist", "triage_nurse", "doctor", "admin"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions.")

    return encounter


def get_latest_template_version(db: Session, department_id: int) -> IntakeTemplateVersion | None:
    """Fetch the latest published intake template version for a department."""
    template = db.scalar(
        select(IntakeTemplate).where(
            IntakeTemplate.department_id == department_id,
            IntakeTemplate.is_active.is_(True),
        )
    )
    if template is None:
        return None
    return db.scalar(
        select(IntakeTemplateVersion)
        .where(
            IntakeTemplateVersion.template_id == template.id,
            IntakeTemplateVersion.is_published.is_(True),
        )
        .order_by(IntakeTemplateVersion.version_number.desc())
    )


def get_latest_consent(db: Session, encounter_id: int) -> Consent | None:
    """Return the most recent consent record for an encounter."""
    return db.scalar(
        select(Consent)
        .where(Consent.encounter_id == encounter_id)
        .order_by(Consent.created_at.desc(), Consent.id.desc())
    )


def has_active_consent(consent: Consent | None) -> bool:
    """Return True when consent was accepted and has not been withdrawn."""
    return bool(consent is not None and consent.accepted and consent.withdrawn_at is None)


def build_emergency_notice(db: Session, encounter_id: int) -> EmergencyNoticePayload:
    """Load persisted deterministic emergency symptom warnings for an encounter."""
    events = db.scalars(
        select(RedFlagEvent)
        .where(
            RedFlagEvent.encounter_id == encounter_id,
            RedFlagEvent.rule_category == "emergency_symptom",
        )
        .order_by(RedFlagEvent.triggered_at.desc(), RedFlagEvent.id.desc())
    ).all()
    active = [ev for ev in events if ev.resolution_state in {"active", "escalated", "acknowledged"}]
    return EmergencyNoticePayload(
        has_active_warning=len(active) > 0,
        disclaimer_en=EMERGENCY_DISCLAIMER_EN,
        disclaimer_hi=EMERGENCY_DISCLAIMER_HI,
        warnings=[EmergencyWarningOut.model_validate(ev) for ev in events],
    )


def record_or_update_consent(
    db: Session,
    *,
    encounter: Encounter,
    payload: ConsentRequest,
    actor: CurrentActor,
    ip_address: str,
) -> Consent:
    """Persist patient consent acceptance or refusal with audit logging."""
    now = utc_now()
    consent = Consent(
        encounter_id=encounter.id,
        patient_id=encounter.patient_id,
        consent_type="opd_case_taking_and_documentation",
        consent_version=payload.consent_version,
        language=payload.language,
        accepted=payload.accepted,
        accepted_at=now if payload.accepted else None,
        withdrawn_at=None,
        recorded_by_user_id=actor.user.id if actor.user else None,
    )
    encounter.selected_language = payload.language
    db.add(consent)
    db.flush()

    record_audit_event(
        db,
        event_type="consent_recorded" if payload.accepted else "consent_declined",
        actor_user_id=actor.user.id if actor.user else None,
        actor_role=actor.role,
        target_type="consent",
        target_id=str(consent.id),
        encounter_id=encounter.id,
        ip_address=ip_address,
        details={"accepted": payload.accepted, "language": payload.language, "version": payload.consent_version},
    )
    db.commit()
    db.refresh(consent)
    return consent


def withdraw_consent(
    db: Session,
    *,
    encounter: Encounter,
    actor: CurrentActor,
    ip_address: str,
) -> Consent:
    """Withdraw previously granted intake consent for an encounter."""
    consent = get_latest_consent(db, encounter.id)
    if consent is None or not has_active_consent(consent):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No active consent to withdraw.")

    now = utc_now()
    consent.accepted = False
    consent.withdrawn_at = now
    record_audit_event(
        db,
        event_type="consent_withdrawn",
        actor_user_id=actor.user.id if actor.user else None,
        actor_role=actor.role,
        target_type="consent",
        target_id=str(consent.id),
        encounter_id=encounter.id,
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(consent)
    return consent


def _sync_patient_reported_allergies(
    db: Session,
    *,
    encounter: Encounter,
    answers_by_key: dict[str, InterviewAnswer],
    actor: CurrentActor,
) -> None:
    """Create non-destructive patient_reported allergy rows from structured intake chips/text."""
    allergy_ans = answers_by_key.get("known_allergies")
    if allergy_ans is None or allergy_ans.answer_state != "reported_present":
        return

    val = allergy_ans.answer_value_json
    selected_chips: list[str] = []
    free_text = (allergy_ans.original_text or "").strip()
    if isinstance(val, dict):
        chips = val.get("selected") or val.get("chips") or []
        if isinstance(chips, list):
            selected_chips = [str(c).lower() for c in chips]
        if not free_text and isinstance(val.get("text"), str):
            free_text = val["text"].strip()

    if "no_known_allergies" in selected_chips and not free_text:
        return

    existing_names = {
        row.allergen_name.lower()
        for row in db.scalars(
            select(Allergy).where(Allergy.patient_id == encounter.patient_id, Allergy.is_active.is_(True))
        ).all()
    }

    for chip in selected_chips:
        if chip in ALLERGY_CHIP_TO_CATALOG_CODE:
            cat_code, label = ALLERGY_CHIP_TO_CATALOG_CODE[chip]
            if label.lower() in existing_names:
                continue
            catalog_row = db.scalar(select(AllergenCatalog).where(AllergenCatalog.code == cat_code))
            db.add(
                Allergy(
                    patient_id=encounter.patient_id,
                    encounter_id=encounter.id,
                    allergen_catalog_id=catalog_row.id if catalog_row else None,
                    allergen_name=label,
                    reaction=free_text or "Patient-reported during OPD kiosk intake",
                    severity="unknown",
                    source="patient_reported",
                    is_active=True,
                    recorded_by_user_id=actor.user.id if actor.user else None,
                )
            )
            existing_names.add(label.lower())

    if free_text and not selected_chips:
        label = free_text[:140]
        if label.lower() not in existing_names:
            db.add(
                Allergy(
                    patient_id=encounter.patient_id,
                    encounter_id=encounter.id,
                    allergen_catalog_id=None,
                    allergen_name=label,
                    reaction="Patient-reported free text during intake",
                    severity="unknown",
                    source="patient_reported",
                    is_active=True,
                    recorded_by_user_id=actor.user.id if actor.user else None,
                )
            )


def _sync_emergency_warnings(db: Session, *, encounter: Encounter, all_answers: list[InterviewAnswer]) -> None:
    """Persist new deterministic emergency symptom warning events without duplicating active ones."""
    matches = evaluate_emergency_symptom_rules(all_answers)
    if not matches:
        return

    existing_active_rules = {
        ev.rule_id
        for ev in db.scalars(
            select(RedFlagEvent).where(
                RedFlagEvent.encounter_id == encounter.id,
                RedFlagEvent.rule_category == "emergency_symptom",
                RedFlagEvent.resolution_state.in_(["active", "escalated", "acknowledged"]),
            )
        ).all()
    }
    now = utc_now()
    for m in matches:
        if m.rule_id in existing_active_rules:
            continue
        db.add(
            RedFlagEvent(
                encounter_id=encounter.id,
                rule_id=m.rule_id,
                rule_version=EMERGENCY_RULE_VERSION,
                rule_category="emergency_symptom",
                severity=m.severity,
                title=m.title,
                title_hi=m.title_hi,
                matched_input_json=m.matched_input,
                is_demo_rule=True,
                resolution_state="active",
                triggered_at=now,
            )
        )


def save_interview_answers(
    db: Session,
    *,
    encounter: Encounter,
    template_version_id: int | None,
    answers_in: list[InterviewAnswerInput],
    actor: CurrentActor,
) -> tuple[list[InterviewAnswer], EmergencyNoticePayload]:
    """Upsert structured answers after verifying consent and encounter editability."""
    if encounter.status not in PATIENT_EDITABLE_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Encounter intake can no longer be edited after clinical review begins.",
        )

    consent = get_latest_consent(db, encounter.id)
    if not has_active_consent(consent):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Patient consent must be accepted before recording intake answers.",
        )

    if template_version_id is not None:
        tmpl = db.get(IntakeTemplateVersion, template_version_id)
        if tmpl is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Intake template version not found.")

    now = utc_now()
    existing_map = {
        ans.question_key: ans
        for ans in db.scalars(select(InterviewAnswer).where(InterviewAnswer.encounter_id == encounter.id)).all()
    }

    for item in answers_in:
        row = existing_map.get(item.question_key)
        if row is None:
            row = InterviewAnswer(
                encounter_id=encounter.id,
                template_version_id=template_version_id,
                section=item.section,
                question_key=item.question_key,
                question_label_snapshot=item.question_label_snapshot,
                answer_state=item.answer_state,
                answer_value_json=item.answer_value_json,
                original_text=item.original_text,
                language=item.language,
                answered_at=now,
            )
            db.add(row)
            existing_map[item.question_key] = row
        else:
            row.template_version_id = template_version_id or row.template_version_id
            row.section = item.section
            row.question_label_snapshot = item.question_label_snapshot
            row.answer_state = item.answer_state
            row.answer_value_json = item.answer_value_json
            row.original_text = item.original_text
            row.language = item.language
            row.answered_at = now

    if encounter.intake_started_at is None:
        encounter.intake_started_at = now
    if encounter.status == "registered":
        encounter.status = "kiosk_in_progress"

    db.flush()
    all_answers = list(
        db.scalars(
            select(InterviewAnswer)
            .where(InterviewAnswer.encounter_id == encounter.id)
            .order_by(InterviewAnswer.id.asc())
        ).all()
    )
    _sync_emergency_warnings(db, encounter=encounter, all_answers=all_answers)
    db.commit()

    notice = build_emergency_notice(db, encounter.id)
    return all_answers, notice


def submit_patient_intake(
    db: Session,
    *,
    encounter: Encounter,
    actor: CurrentActor,
    ip_address: str,
) -> tuple[Encounter, EmergencyNoticePayload]:
    """Validate required fields, mark intake completed, sync patient-reported allergies, and audit."""
    if encounter.status not in PATIENT_EDITABLE_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Encounter intake is locked for patient edits.",
        )

    consent = get_latest_consent(db, encounter.id)
    if not has_active_consent(consent):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Patient consent is required before submitting intake.",
        )

    answers = db.scalars(select(InterviewAnswer).where(InterviewAnswer.encounter_id == encounter.id)).all()
    by_key = {a.question_key: a for a in answers}

    missing_required: list[str] = []
    for req_key in REQUIRED_INTAKE_KEYS:
        ans = by_key.get(req_key)
        if ans is None or ans.answer_state != "reported_present":
            missing_required.append(req_key)
    if missing_required:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Required intake answers missing: {', '.join(missing_required)}",
        )

    now = utc_now()
    prev_status = encounter.status
    encounter.status = "intake_completed"
    if encounter.intake_completed_at is None:
        encounter.intake_completed_at = now

    if prev_status != "intake_completed":
        db.add(
            EncounterStatusHistory(
                encounter_id=encounter.id,
                from_status=prev_status,
                to_status="intake_completed",
                to_department_id=encounter.department_id,
                action="patient_intake_submitted",
                notes="Patient reviewed and submitted guided clinical history intake.",
                actor_user_id=actor.user.id if actor.user else None,
                created_at=now,
            )
        )

    _sync_patient_reported_allergies(db, encounter=encounter, answers_by_key=by_key, actor=actor)
    _sync_emergency_warnings(db, encounter=encounter, all_answers=answers)

    record_audit_event(
        db,
        event_type="intake_submitted",
        actor_user_id=actor.user.id if actor.user else None,
        actor_role=actor.role,
        target_type="encounter",
        target_id=str(encounter.id),
        encounter_id=encounter.id,
        ip_address=ip_address,
        details={"answered_count": len(answers), "language": encounter.selected_language},
    )
    db.commit()
    db.refresh(encounter)
    return encounter, build_emergency_notice(db, encounter.id)


def build_intake_workspace(db: Session, encounter: Encounter, actor: CurrentActor) -> PatientIntakeWorkspaceOut:
    """Assemble the bilingual template, consent state, saved answers, and emergency warnings."""
    dept: Department = encounter.department
    tmpl_ver = get_latest_template_version(db, dept.id)
    consent = get_latest_consent(db, encounter.id)

    # Patients must accept consent before viewing/resuming saved clinical answers.
    if actor.role == "patient" and not has_active_consent(consent):
        answers: list[InterviewAnswer] = []
    else:
        answers = list(
            db.scalars(
                select(InterviewAnswer)
                .where(InterviewAnswer.encounter_id == encounter.id)
                .order_by(InterviewAnswer.id.asc())
            ).all()
        )

    notice = build_emergency_notice(db, encounter.id)
    return PatientIntakeWorkspaceOut(
        encounter_id=encounter.id,
        encounter_code=encounter.encounter_code,
        token_display=encounter.token_display,
        status=encounter.status,
        selected_language=encounter.selected_language,
        department_code=dept.code,
        department_name=dept.name,
        department_name_hi=dept.name_hi,
        template_version_id=tmpl_ver.id if tmpl_ver else None,
        template_schema=tmpl_ver.schema_json if tmpl_ver else None,
        consent=ConsentOut.model_validate(consent) if consent else None,
        answers=[InterviewAnswerOut.model_validate(a) for a in answers],
        emergency_notice=notice,
        editable_by_patient=encounter.status in PATIENT_EDITABLE_STATUSES,
        intake_started_at=encounter.intake_started_at,
        intake_completed_at=encounter.intake_completed_at,
    )


def build_patient_status(db: Session, encounter: Encounter) -> PatientEncounterStatusOut:
    """Return safe encounter status visible to the patient without exposing staff clinical notes."""
    consent = get_latest_consent(db, encounter.id)
    answers = db.scalars(select(InterviewAnswer).where(InterviewAnswer.encounter_id == encounter.id)).all()
    notice = build_emergency_notice(db, encounter.id)
    room = (
        encounter.doctor.consultation_room
        if encounter.doctor and encounter.doctor.consultation_room
        else encounter.department.room_number
    )
    return PatientEncounterStatusOut(
        encounter_id=encounter.id,
        encounter_code=encounter.encounter_code,
        token_display=encounter.token_display,
        status=encounter.status,
        department_name=encounter.department.name,
        department_name_hi=encounter.department.name_hi,
        room_number=room,
        selected_language=encounter.selected_language,
        consent_accepted=has_active_consent(consent),
        answered_count=len(answers),
        intake_completed_at=encounter.intake_completed_at,
        has_emergency_warning=notice.has_active_warning,
        emergency_disclaimer_en=notice.disclaimer_en if notice.has_active_warning else None,
        emergency_disclaimer_hi=notice.disclaimer_hi if notice.has_active_warning else None,
        last_updated_at=encounter.updated_at,
    )
