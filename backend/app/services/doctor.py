"""Doctor clinical review, queue actions, allergy cross-check, notes, prescriptions, and follow-up comparison."""

from datetime import date
import secrets
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import CurrentActor
from app.db.base import utc_now
from app.db.seed import normalize_text
from app.models.clinical import (
    AllergenCatalog,
    Allergy,
    ClinicalNote,
    EncounterAIDraft,
    EncounterVital,
    MedicineIngredientMapping,
    Prescription,
    RedFlagEvent,
)
from app.models.document import MedicalDocument
from app.models.hospital import Department, DoctorProfile
from app.models.intake import InterviewAnswer
from app.models.patient import Encounter, EncounterStatusHistory
from app.schemas.doctor import (
    AllergyCheckResultOut,
    AllergyWarningItem,
    ClinicalNoteAmendRequest,
    ClinicalNoteOut,
    ClinicalNoteUpsertRequest,
    DoctorEncounterDetailOut,
    DoctorQueueItemOut,
    DraftEditRequest,
    EncounterAIDraftOut,
    EncounterTransferRequest,
    FollowUpComparisonOut,
    MedicationItem,
    PatientAllergyOut,
    PrescriptionCreateRequest,
    PrescriptionOut,
    PrescriptionSignRequest,
    VitalComparisonMetric,
)
from app.schemas.document import MedicalDocumentOut
from app.schemas.intake import InterviewAnswerOut
from app.schemas.triage import RedFlagEventOut, VitalSignOut
from app.services.audit import record_audit_event
from app.services.triage import _serialize_red_flag, _serialize_vital


ACTIVE_DOCTOR_QUEUE_STATUSES = (
    "registered",
    "kiosk_in_progress",
    "intake_completed",
    "triage_completed",
    "waiting_doctor",
    "called",
    "in_consultation",
)
CALLABLE_STATUSES = {"registered", "kiosk_in_progress", "intake_completed", "triage_completed", "waiting_doctor"}
CLOSED_STATUSES = {"completed", "cancelled", "no_show"}


def _get_doctor_profile(db: Session, user_id: int) -> DoctorProfile:
    profile = db.scalar(select(DoctorProfile).where(DoctorProfile.user_id == user_id))
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Active doctor profile is required for clinical sign-off.",
        )
    return profile


def _load_encounter_full(db: Session, encounter_id: int) -> Encounter:
    enc = db.scalar(
        select(Encounter)
        .options(
            joinedload(Encounter.patient),
            joinedload(Encounter.department),
            joinedload(Encounter.doctor).joinedload(DoctorProfile.user),
        )
        .where(Encounter.id == encounter_id)
    )
    if enc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Encounter not found.")
    return enc


def list_doctor_queue(
    db: Session,
    *,
    department_id: int | None = None,
    service_date: date | None = None,
    include_completed: bool = False,
) -> list[DoctorQueueItemOut]:
    """Return encounters ordered strictly by staff-escalated flag, FIFO created_at, and token_number."""
    stmt = select(Encounter).options(joinedload(Encounter.patient), joinedload(Encounter.department))
    if not include_completed:
        stmt = stmt.where(Encounter.status.in_(ACTIVE_DOCTOR_QUEUE_STATUSES))
    if department_id is not None:
        stmt = stmt.where(Encounter.department_id == department_id)
    if service_date is not None:
        stmt = stmt.where(Encounter.service_date == service_date)

    encounters = db.scalars(
        stmt.order_by(Encounter.is_escalated.desc(), Encounter.created_at.asc(), Encounter.token_number.asc())
    ).all()

    items: list[DoctorQueueItemOut] = []
    for enc in encounters:
        active_warnings = db.scalars(
            select(RedFlagEvent.id).where(
                RedFlagEvent.encounter_id == enc.id,
                RedFlagEvent.resolution_state.in_(["active", "escalated"]),
            )
        ).all()
        items.append(
            DoctorQueueItemOut(
                encounter_id=enc.id,
                encounter_code=enc.encounter_code,
                token_display=enc.token_display,
                patient_id=enc.patient_id,
                patient_uhid=enc.patient.uhid,
                patient_name=enc.patient.full_name,
                department_id=enc.department_id,
                department_name=enc.department.name,
                department_name_hi=enc.department.name_hi,
                doctor_id=enc.doctor_id,
                status=enc.status,
                is_escalated=enc.is_escalated,
                active_warning_count=len(active_warnings),
                selected_language=enc.selected_language,
                created_at=enc.created_at,
            )
        )
    return items


def build_follow_up_comparison(db: Session, encounter: Encounter) -> FollowUpComparisonOut:
    """Compare current encounter vitals against the most recent prior encounter with recorded vitals."""
    current_vital = db.scalar(
        select(EncounterVital)
        .where(EncounterVital.encounter_id == encounter.id)
        .order_by(EncounterVital.measured_at.desc(), EncounterVital.id.desc())
    )

    prior_encounters = db.scalars(
        select(Encounter)
        .where(
            Encounter.patient_id == encounter.patient_id,
            Encounter.id != encounter.id,
            Encounter.created_at < encounter.created_at,
            Encounter.status.notin_(["cancelled", "no_show"]),
        )
        .order_by(Encounter.created_at.desc(), Encounter.id.desc())
    ).all()

    prev_enc: Encounter | None = None
    prev_vital: EncounterVital | None = None
    for cand in prior_encounters:
        v = db.scalar(
            select(EncounterVital)
            .where(EncounterVital.encounter_id == cand.id)
            .order_by(EncounterVital.measured_at.desc(), EncounterVital.id.desc())
        )
        if v is not None:
            prev_enc = cand
            prev_vital = v
            break

    comparisons: list[VitalComparisonMetric] = []

    def _fmt_bp(v: EncounterVital | None) -> str | None:
        if v is None or v.systolic_bp is None:
            return None
        return f"{v.systolic_bp}/{v.diastolic_bp if v.diastolic_bp is not None else '-'}"

    def _diff(cur: float | int | None, prev: float | int | None) -> float | None:
        if cur is None or prev is None:
            return None
        return round(float(cur) - float(prev), 2)

    comparisons.append(
        VitalComparisonMetric(
            metric="blood_pressure",
            label="Blood Pressure",
            unit="mmHg",
            previous_value=_fmt_bp(prev_vital),
            current_value=_fmt_bp(current_vital),
            numeric_difference=_diff(
                current_vital.systolic_bp if current_vital else None,
                prev_vital.systolic_bp if prev_vital else None,
            ),
            previous_measured_at=prev_vital.measured_at if prev_vital else None,
            current_measured_at=current_vital.measured_at if current_vital else None,
            previous_source=prev_vital.source if prev_vital else None,
            current_source=current_vital.source if current_vital else None,
        )
    )

    scalar_specs = [
        ("pulse_bpm", "Pulse Rate", "bpm"),
        ("temperature_c", "Body Temperature", "°C"),
        ("spo2_percent", "SpO2", "%"),
        ("respiratory_rate", "Respiratory Rate", "/min"),
        ("weight_kg", "Weight", "kg"),
    ]
    for field, label, unit in scalar_specs:
        p_val = getattr(prev_vital, field, None) if prev_vital else None
        c_val = getattr(current_vital, field, None) if current_vital else None
        comparisons.append(
            VitalComparisonMetric(
                metric=field,
                label=label,
                unit=unit,
                previous_value=str(p_val) if p_val is not None else None,
                current_value=str(c_val) if c_val is not None else None,
                numeric_difference=_diff(c_val, p_val),
                previous_measured_at=prev_vital.measured_at if prev_vital else None,
                current_measured_at=current_vital.measured_at if current_vital else None,
                previous_source=prev_vital.source if prev_vital else None,
                current_source=current_vital.source if current_vital else None,
            )
        )

    return FollowUpComparisonOut(
        has_previous_encounter=prev_enc is not None,
        previous_encounter_code=prev_enc.encounter_code if prev_enc else None,
        previous_encounter_date=prev_enc.service_date if prev_enc else None,
        current_encounter_code=encounter.encounter_code,
        current_encounter_date=encounter.service_date,
        comparisons=comparisons,
    )


def build_doctor_encounter_detail(db: Session, encounter_id: int) -> DoctorEncounterDetailOut:
    """Assemble full clinical review workspace for an authorized doctor."""
    enc = _load_encounter_full(db, encounter_id)
    allergies = db.scalars(
        select(Allergy)
        .where(Allergy.patient_id == enc.patient_id, Allergy.is_active.is_(True))
        .order_by(Allergy.created_at.desc())
    ).all()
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
    docs = db.scalars(
        select(MedicalDocument)
        .options(joinedload(MedicalDocument.extraction))
        .where(MedicalDocument.encounter_id == enc.id)
        .order_by(MedicalDocument.created_at.asc(), MedicalDocument.id.asc())
    ).all()
    drafts = db.scalars(
        select(EncounterAIDraft)
        .where(EncounterAIDraft.encounter_id == enc.id)
        .order_by(EncounterAIDraft.version.desc(), EncounterAIDraft.id.desc())
    ).all()
    notes = db.scalars(
        select(ClinicalNote)
        .where(ClinicalNote.encounter_id == enc.id)
        .order_by(ClinicalNote.version_number.desc(), ClinicalNote.id.desc())
    ).all()
    prescriptions = db.scalars(
        select(Prescription)
        .where(Prescription.encounter_id == enc.id)
        .order_by(Prescription.created_at.desc(), Prescription.id.desc())
    ).all()

    prev_encs = db.scalars(
        select(Encounter)
        .options(joinedload(Encounter.department))
        .where(Encounter.patient_id == enc.patient_id, Encounter.id != enc.id)
        .order_by(Encounter.created_at.desc())
        .limit(10)
    ).all()

    return DoctorEncounterDetailOut(
        encounter_id=enc.id,
        encounter_code=enc.encounter_code,
        token_display=enc.token_display,
        service_date=enc.service_date,
        status=enc.status,
        is_escalated=enc.is_escalated,
        department_id=enc.department_id,
        department_name=enc.department.name,
        department_name_hi=enc.department.name_hi,
        selected_language=enc.selected_language,
        patient={
            "id": enc.patient.id,
            "uhid": enc.patient.uhid,
            "full_name": enc.patient.full_name,
            "date_of_birth": enc.patient.date_of_birth.isoformat() if enc.patient.date_of_birth else None,
            "age_years": enc.patient.age_years,
            "sex": enc.patient.sex,
            "preferred_language": enc.patient.preferred_language,
            "is_synthetic": enc.patient.is_synthetic,
        },
        allergies=[PatientAllergyOut.model_validate(a) for a in allergies],
        intake_answers=[InterviewAnswerOut.model_validate(a) for a in answers],
        vitals=[_serialize_vital(db, v) for v in vitals],
        red_flag_events=[_serialize_red_flag(db, rf) for rf in red_flags],
        documents=[MedicalDocumentOut.model_validate(d) for d in docs],
        ai_drafts=[EncounterAIDraftOut.model_validate(dr) for dr in drafts],
        clinical_notes=[ClinicalNoteOut.model_validate(n) for n in notes],
        prescriptions=[PrescriptionOut.model_validate(p) for p in prescriptions],
        previous_encounters=[
            {
                "encounter_id": pe.id,
                "encounter_code": pe.encounter_code,
                "service_date": pe.service_date.isoformat(),
                "department_name": pe.department.name,
                "status": pe.status,
                "token_display": pe.token_display,
            }
            for pe in prev_encs
        ],
        follow_up_comparison=build_follow_up_comparison(db, enc),
    )


def edit_ai_draft(
    db: Session,
    *,
    draft_id: int,
    payload: DraftEditRequest,
    actor: CurrentActor,
    ip_address: str,
) -> EncounterAIDraftOut:
    """Allow an authorized doctor to edit or mark an AI/demo summary draft reviewed."""
    assert actor.user is not None
    draft = db.get(EncounterAIDraft, draft_id)
    if draft is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="AI summary draft not found.")

    content = dict(draft.draft_content_json)
    if payload.chief_complaint is not None:
        content["chief_complaint"] = {"text": payload.chief_complaint, "provenance": "Doctor-reviewed"}
    if payload.history_of_present_illness is not None:
        content["history_of_present_illness"] = {
            "text": payload.history_of_present_illness,
            "provenance": "Doctor-reviewed",
        }
    if payload.relevant_medical_history is not None:
        content["relevant_medical_history"] = {
            "text": payload.relevant_medical_history,
            "provenance": "Doctor-reviewed",
        }
    if payload.surgical_history is not None:
        content["surgical_history"] = {"text": payload.surgical_history, "provenance": "Doctor-reviewed"}
    if payload.family_and_personal_history is not None:
        content["family_and_personal_history"] = {
            "text": payload.family_and_personal_history,
            "provenance": "Doctor-reviewed",
        }

    content["summary_status"] = payload.review_status
    draft.draft_content_json = content
    draft.review_status = payload.review_status
    draft.reviewer_user_id = actor.user.id
    draft.review_timestamp = utc_now()

    record_audit_event(
        db,
        event_type="summary_draft_edited",
        actor_user_id=actor.user.id,
        actor_role=actor.role,
        target_type="encounter_ai_draft",
        target_id=str(draft.id),
        encounter_id=draft.encounter_id,
        ip_address=ip_address,
        details={"review_status": payload.review_status},
    )
    db.commit()
    db.refresh(draft)
    return EncounterAIDraftOut.model_validate(draft)


def _lookup_medicine_mapping(db: Session, medicine_name: str) -> MedicineIngredientMapping | None:
    norm = normalize_text(medicine_name)
    exact = db.scalar(
        select(MedicineIngredientMapping).where(MedicineIngredientMapping.normalized_medicine_name == norm)
    )
    if exact is not None:
        return exact

    all_mappings = db.scalars(select(MedicineIngredientMapping)).all()
    for m in all_mappings:
        ing_norm = normalize_text(m.generic_ingredient)
        base_med = m.normalized_medicine_name.split()[0]
        if base_med and (base_med in norm or ing_norm in norm):
            return m
    return None


def run_allergy_cross_check(
    db: Session,
    *,
    patient_id: int,
    medications: list[MedicationItem],
) -> AllergyCheckResultOut:
    """Perform deterministic structured ingredient/allergen cross-check without assuming unmapped safety."""
    allergies = db.scalars(
        select(Allergy).where(Allergy.patient_id == patient_id, Allergy.is_active.is_(True))
    ).all()
    catalog_by_id = {row.id: row for row in db.scalars(select(AllergenCatalog)).all()}

    warnings: list[AllergyWarningItem] = []
    has_conflict = False
    has_unmapped = False

    for med in medications:
        mapping = _lookup_medicine_mapping(db, med.medicine_name)
        if mapping is None:
            has_unmapped = True
            warnings.append(
                AllergyWarningItem(
                    medicine_name=med.medicine_name,
                    mapped_ingredient=None,
                    allergen_group=None,
                    matched_allergy_id=None,
                    matched_allergen_name=None,
                    matched_reaction=None,
                    warning_type="mapping_unavailable",
                    message=(
                        f"Automated ingredient mapping unavailable for '{med.medicine_name}'. "
                        "Manual allergy review by the doctor is required."
                    ),
                )
            )
            continue

        for allergy in allergies:
            allergy_catalog = (
                catalog_by_id.get(allergy.allergen_catalog_id) if allergy.allergen_catalog_id else None
            )
            allergy_group = allergy_catalog.allergen_group if allergy_catalog else None
            allergy_name_norm = normalize_text(allergy.allergen_name)
            ing_norm = normalize_text(mapping.generic_ingredient)

            matched_by_catalog = bool(
                mapping.allergen_catalog_id
                and allergy.allergen_catalog_id
                and mapping.allergen_catalog_id == allergy.allergen_catalog_id
            )
            matched_by_group = bool(
                mapping.allergen_group and allergy_group and mapping.allergen_group == allergy_group
            )
            matched_by_ingredient = bool(ing_norm in allergy_name_norm or allergy_name_norm in ing_norm)

            if matched_by_catalog or matched_by_group or matched_by_ingredient:
                has_conflict = True
                warnings.append(
                    AllergyWarningItem(
                        medicine_name=med.medicine_name,
                        mapped_ingredient=mapping.generic_ingredient,
                        allergen_group=mapping.allergen_group,
                        matched_allergy_id=allergy.id,
                        matched_allergen_name=allergy.allergen_name,
                        matched_reaction=allergy.reaction,
                        warning_type="conflict_detected",
                        message=(
                            f"Potential allergy conflict: '{med.medicine_name}' maps to "
                            f"'{mapping.generic_ingredient}' ({mapping.allergen_group or 'mapped class'}), "
                            f"matching recorded allergy '{allergy.allergen_name}'."
                        ),
                    )
                )

    if has_conflict:
        status_str = "potential_conflict_detected"
    elif has_unmapped:
        status_str = "mapping_unavailable"
    else:
        status_str = "no_known_conflict_in_catalog"

    return AllergyCheckResultOut(
        allergy_check_status=status_str,
        requires_doctor_review=has_conflict or has_unmapped,
        warnings=warnings,
        disclaimer=(
            "Prototype consistency check only — not a complete drug-allergy knowledge base. "
            "Absence of a matching allergy never guarantees a medicine is safe."
        ),
    )


def upsert_clinical_note(
    db: Session,
    *,
    encounter_id: int,
    note_id: int | None,
    payload: ClinicalNoteUpsertRequest,
    actor: CurrentActor,
    ip_address: str,
) -> ClinicalNote:
    """Create or edit an unsigned doctor note (signed notes cannot be overwritten)."""
    assert actor.user is not None
    _get_doctor_profile(db, actor.user.id)
    enc = _load_encounter_full(db, encounter_id)

    if note_id is not None:
        note = db.get(ClinicalNote, note_id)
        if note is None or note.encounter_id != enc.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Clinical note not found.")
        if note.is_signed:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Signed clinical notes cannot be overwritten. Create a traceable amendment instead.",
            )
    else:
        max_ver = db.scalar(
            select(ClinicalNote.version_number)
            .where(ClinicalNote.encounter_id == enc.id)
            .order_by(ClinicalNote.version_number.desc())
        ) or 0
        note = ClinicalNote(
            encounter_id=enc.id,
            author_user_id=actor.user.id,
            version_number=int(max_ver) + 1,
        )
        db.add(note)

    note.source_ai_draft_id = payload.source_ai_draft_id
    note.chief_complaint = payload.chief_complaint
    note.history_of_present_illness = payload.history_of_present_illness
    note.past_medical_history = payload.past_medical_history
    note.examination_notes = payload.examination_notes
    note.clinical_impression = payload.clinical_impression
    note.advice_and_plan = payload.advice_and_plan
    note.follow_up_date = payload.follow_up_date
    note.status = payload.status
    db.flush()

    record_audit_event(
        db,
        event_type="clinical_note_saved",
        actor_user_id=actor.user.id,
        actor_role=actor.role,
        target_type="clinical_note",
        target_id=str(note.id),
        encounter_id=enc.id,
        ip_address=ip_address,
        details={"status": note.status, "version_number": note.version_number},
    )
    db.commit()
    db.refresh(note)
    return note


def sign_clinical_note(
    db: Session,
    *,
    encounter_id: int,
    note_id: int,
    actor: CurrentActor,
    ip_address: str,
) -> ClinicalNote:
    """Finalize and sign a doctor's clinical note and mark any linked AI draft reviewed."""
    assert actor.user is not None
    _get_doctor_profile(db, actor.user.id)
    enc = _load_encounter_full(db, encounter_id)
    note = db.get(ClinicalNote, note_id)
    if note is None or note.encounter_id != enc.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Clinical note not found.")
    if note.is_signed:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Clinical note is already signed.")

    now = utc_now()
    note.is_signed = True
    note.status = "reviewed"
    note.signed_at = now
    note.signed_by_user_id = actor.user.id

    if note.source_ai_draft_id:
        draft = db.get(EncounterAIDraft, note.source_ai_draft_id)
        if draft is not None:
            draft.review_status = "reviewed"
            draft.reviewer_user_id = actor.user.id
            draft.review_timestamp = now

    prev_status = enc.status
    if enc.status not in CLOSED_STATUSES:
        enc.status = "reviewed"
        db.add(
            EncounterStatusHistory(
                encounter_id=enc.id,
                from_status=prev_status,
                to_status="reviewed",
                to_department_id=enc.department_id,
                action="clinical_note_signed",
                notes=f"Clinical note v{note.version_number} signed by doctor.",
                actor_user_id=actor.user.id,
                created_at=now,
            )
        )

    record_audit_event(
        db,
        event_type="clinical_note_signed",
        actor_user_id=actor.user.id,
        actor_role=actor.role,
        target_type="clinical_note",
        target_id=str(note.id),
        encounter_id=enc.id,
        ip_address=ip_address,
        details={"version_number": note.version_number},
    )
    db.commit()
    db.refresh(note)
    return note


def amend_clinical_note(
    db: Session,
    *,
    encounter_id: int,
    note_id: int,
    payload: ClinicalNoteAmendRequest,
    actor: CurrentActor,
    ip_address: str,
) -> ClinicalNote:
    """Create a traceable signed amendment linked to a previously signed clinical note."""
    assert actor.user is not None
    _get_doctor_profile(db, actor.user.id)
    parent = db.get(ClinicalNote, note_id)
    if parent is None or parent.encounter_id != encounter_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Original clinical note not found.")
    if not parent.is_signed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsigned notes can be edited directly without creating an amendment.",
        )

    now = utc_now()
    max_ver = db.scalar(
        select(ClinicalNote.version_number)
        .where(ClinicalNote.encounter_id == encounter_id)
        .order_by(ClinicalNote.version_number.desc())
    ) or parent.version_number

    amended = ClinicalNote(
        encounter_id=encounter_id,
        author_user_id=actor.user.id,
        source_ai_draft_id=parent.source_ai_draft_id,
        version_number=int(max_ver) + 1,
        chief_complaint=payload.chief_complaint if payload.chief_complaint is not None else parent.chief_complaint,
        history_of_present_illness=(
            payload.history_of_present_illness
            if payload.history_of_present_illness is not None
            else parent.history_of_present_illness
        ),
        past_medical_history=(
            payload.past_medical_history
            if payload.past_medical_history is not None
            else parent.past_medical_history
        ),
        examination_notes=(
            payload.examination_notes if payload.examination_notes is not None else parent.examination_notes
        ),
        clinical_impression=(
            payload.clinical_impression if payload.clinical_impression is not None else parent.clinical_impression
        ),
        advice_and_plan=payload.advice_and_plan if payload.advice_and_plan is not None else parent.advice_and_plan,
        follow_up_date=payload.follow_up_date if payload.follow_up_date is not None else parent.follow_up_date,
        status="amended",
        is_signed=True,
        signed_at=now,
        signed_by_user_id=actor.user.id,
        amendment_reason=payload.amendment_reason.strip(),
        parent_note_id=parent.id,
    )
    db.add(amended)
    db.flush()

    record_audit_event(
        db,
        event_type="clinical_note_amended",
        actor_user_id=actor.user.id,
        actor_role=actor.role,
        target_type="clinical_note",
        target_id=str(amended.id),
        encounter_id=encounter_id,
        ip_address=ip_address,
        details={
            "parent_note_id": parent.id,
            "version_number": amended.version_number,
            "amendment_reason": amended.amendment_reason,
        },
    )
    db.commit()
    db.refresh(amended)
    return amended


def create_draft_prescription(
    db: Session,
    *,
    encounter_id: int,
    payload: PrescriptionCreateRequest,
    actor: CurrentActor,
    ip_address: str,
) -> Prescription:
    """Create a draft outpatient prescription with deterministic allergy cross-check results."""
    assert actor.user is not None
    doctor = _get_doctor_profile(db, actor.user.id)
    enc = _load_encounter_full(db, encounter_id)

    check = (
        run_allergy_cross_check(db, patient_id=enc.patient_id, medications=payload.medications)
        if payload.medications
        else AllergyCheckResultOut(
            allergy_check_status="no_known_conflict_in_catalog",
            requires_doctor_review=False,
            warnings=[],
            disclaimer="No medications listed.",
        )
    )

    rx_num = f"RX-{utc_now().strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"
    rx = Prescription(
        prescription_number=rx_num,
        encounter_id=enc.id,
        doctor_id=doctor.id,
        clinical_impression=payload.clinical_impression,
        follow_up_date=payload.follow_up_date,
        general_advice=payload.general_advice,
        medications_json=[m.model_dump() for m in payload.medications],
        allergy_check_status=check.allergy_check_status,
        allergy_warnings_json=[w.model_dump() for w in check.warnings] if check.warnings else None,
        status="draft",
    )
    db.add(rx)
    db.flush()

    record_audit_event(
        db,
        event_type="prescription_draft_created",
        actor_user_id=actor.user.id,
        actor_role=actor.role,
        target_type="prescription",
        target_id=str(rx.id),
        encounter_id=enc.id,
        ip_address=ip_address,
        details={"prescription_number": rx.prescription_number, "allergy_check_status": rx.allergy_check_status},
    )
    db.commit()
    db.refresh(rx)
    return rx


def sign_prescription(
    db: Session,
    *,
    prescription_id: int,
    payload: PrescriptionSignRequest,
    actor: CurrentActor,
    ip_address: str,
) -> Prescription:
    """Sign an outpatient prescription after enforcing allergy conflict acknowledgement."""
    assert actor.user is not None
    doctor = _get_doctor_profile(db, actor.user.id)
    rx = db.get(Prescription, prescription_id)
    if rx is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prescription not found.")
    if rx.doctor_id != doctor.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the prescribing doctor may sign.")
    if rx.status == "signed":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Prescription is already signed.")

    enc = _load_encounter_full(db, rx.encounter_id)
    meds = [MedicationItem.model_validate(item) for item in rx.medications_json]
    check = (
        run_allergy_cross_check(db, patient_id=enc.patient_id, medications=meds)
        if meds
        else AllergyCheckResultOut(
            allergy_check_status="no_known_conflict_in_catalog",
            requires_doctor_review=False,
            warnings=[],
            disclaimer="No medications listed.",
        )
    )

    rx.allergy_check_status = check.allergy_check_status
    rx.allergy_warnings_json = [w.model_dump() for w in check.warnings] if check.warnings else None

    if check.allergy_check_status == "potential_conflict_detected":
        if not payload.allergy_override_reason or len(payload.allergy_override_reason.strip()) < 3:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Potential allergy conflict detected. Provide an explicit allergy_override_reason "
                    "to acknowledge and proceed with sign-off."
                ),
            )
        rx.allergy_override_reason = payload.allergy_override_reason.strip()
        record_audit_event(
            db,
            event_type="allergy_conflict_overridden",
            actor_user_id=actor.user.id,
            actor_role=actor.role,
            target_type="prescription",
            target_id=str(rx.id),
            encounter_id=enc.id,
            ip_address=ip_address,
            details={"override_reason": rx.allergy_override_reason},
        )
    elif check.allergy_check_status == "mapping_unavailable" and not payload.acknowledge_unmapped_review:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "One or more medicines lack automated allergy catalog mappings. "
                "Confirm acknowledge_unmapped_review after manual review."
            ),
        )

    now = utc_now()
    rx.status = "signed"
    rx.signed_at = now

    prev_status = enc.status
    if enc.status not in CLOSED_STATUSES:
        enc.status = "completed"
        enc.completed_at = now
        db.add(
            EncounterStatusHistory(
                encounter_id=enc.id,
                from_status=prev_status,
                to_status="completed",
                to_department_id=enc.department_id,
                action="prescription_signed",
                notes=f"Prescription {rx.prescription_number} signed.",
                actor_user_id=actor.user.id,
                created_at=now,
            )
        )

    record_audit_event(
        db,
        event_type="prescription_signed",
        actor_user_id=actor.user.id,
        actor_role=actor.role,
        target_type="prescription",
        target_id=str(rx.id),
        encounter_id=enc.id,
        ip_address=ip_address,
        details={"prescription_number": rx.prescription_number, "allergy_check_status": rx.allergy_check_status},
    )
    db.commit()
    db.refresh(rx)
    return rx


def perform_queue_action(
    db: Session,
    *,
    encounter_id: int | None,
    action: str,
    actor: CurrentActor,
    ip_address: str,
    department_id: int | None = None,
) -> Encounter:
    """Execute backend-authorized doctor queue transitions (call_next, recall, no_show)."""
    assert actor.user is not None
    doctor = _get_doctor_profile(db, actor.user.id)
    now = utc_now()

    if action == "call_next":
        target_dept = department_id or doctor.department_id
        enc = db.scalar(
            select(Encounter)
            .where(Encounter.department_id == target_dept, Encounter.status.in_(list(CALLABLE_STATUSES)))
            .order_by(Encounter.is_escalated.desc(), Encounter.created_at.asc(), Encounter.token_number.asc())
        )
        if enc is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No waiting patients in queue.")
    else:
        assert encounter_id is not None
        enc = db.get(Encounter, encounter_id)
        if enc is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Encounter not found.")

    prev_status = enc.status
    if action in {"call_next", "call"}:
        if enc.status not in CALLABLE_STATUSES:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Cannot call encounter from status '{enc.status}'.",
            )
        enc.status = "called"
        enc.called_at = now
        if enc.doctor_id is None:
            enc.doctor_id = doctor.id
        history_action = "token_called"
    elif action == "recall":
        if enc.status not in {"called", "in_consultation"}:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Only a currently called or in-consultation token can be recalled.",
            )
        enc.called_at = now
        history_action = "token_recalled"
    elif action == "no_show":
        if enc.status in CLOSED_STATUSES or enc.status == "reviewed":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Cannot mark encounter as no-show from status '{enc.status}'.",
            )
        enc.status = "no_show"
        enc.completed_at = now
        history_action = "marked_no_show"
    else:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported queue action.")

    db.add(
        EncounterStatusHistory(
            encounter_id=enc.id,
            from_status=prev_status,
            to_status=enc.status,
            to_department_id=enc.department_id,
            action=history_action,
            notes=f"Queue action '{action}' by {actor.user.full_name}.",
            actor_user_id=actor.user.id,
            created_at=now,
        )
    )
    record_audit_event(
        db,
        event_type=f"queue_{history_action}",
        actor_user_id=actor.user.id,
        actor_role=actor.role,
        target_type="encounter",
        target_id=str(enc.id),
        encounter_id=enc.id,
        ip_address=ip_address,
        details={"from_status": prev_status, "to_status": enc.status},
    )
    db.commit()
    db.refresh(enc)
    return enc


def transfer_encounter_department(
    db: Session,
    *,
    encounter_id: int,
    payload: EncounterTransferRequest,
    actor: CurrentActor,
    ip_address: str,
) -> Encounter:
    """Transfer an active encounter to another department while preserving all history."""
    assert actor.user is not None
    enc = db.get(Encounter, encounter_id)
    if enc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Encounter not found.")
    if enc.status in CLOSED_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot transfer closed encounter in status '{enc.status}'.",
        )

    target_dept = db.scalar(
        select(Department).where(Department.id == payload.target_department_id, Department.is_active.is_(True))
    )
    if target_dept is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target active department not found.")
    if target_dept.id == enc.department_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Encounter is already in this department.")

    target_doc_id: int | None = None
    if payload.target_doctor_id is not None:
        doc = db.get(DoctorProfile, payload.target_doctor_id)
        if doc is None or doc.department_id != target_dept.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Target doctor does not belong to target department.",
            )
        target_doc_id = doc.id

    now = utc_now()
    prev_dept_id = enc.department_id
    prev_status = enc.status
    enc.department_id = target_dept.id
    enc.doctor_id = target_doc_id
    enc.status = "waiting_doctor"
    enc.called_at = None

    db.add(
        EncounterStatusHistory(
            encounter_id=enc.id,
            from_status=prev_status,
            to_status="waiting_doctor",
            from_department_id=prev_dept_id,
            to_department_id=target_dept.id,
            action="department_transfer",
            notes=payload.reason.strip(),
            actor_user_id=actor.user.id,
            created_at=now,
        )
    )
    record_audit_event(
        db,
        event_type="department_transfer",
        actor_user_id=actor.user.id,
        actor_role=actor.role,
        target_type="encounter",
        target_id=str(enc.id),
        encounter_id=enc.id,
        ip_address=ip_address,
        details={
            "from_department_id": prev_dept_id,
            "to_department_id": target_dept.id,
            "reason": payload.reason.strip(),
        },
    )
    db.commit()
    db.refresh(enc)
    return enc
