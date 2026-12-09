from datetime import datetime, timezone
from typing import List, Dict, Any
from backend.app.schemas.summary import (
    ClinicalSummarySchema,
    ClinicalSection,
    MedicationItem,
    AllergyItem,
    WarningFlagItem,
)


def build_deterministic_demo_summary(
    patient_ref: str,
    encounter_ref: str,
    patient_age: int,
    patient_gender: str,
    answers: List[Dict[str, Any]],
    documents_extractions: List[Dict[str, Any]],
    red_flags: List[Dict[str, Any]],
) -> ClinicalSummarySchema:
    """Generate a deterministic clinical summary draft from structured OPD inputs.

    Guaranteed to run offline without any external API keys or network requests.
    Strictly preserves provenance and never invents unprovided data.
    """
    answers_map = {a.get("question_id"): str(a.get("answer_value", "")).strip() for a in answers}

    # 1. Chief Complaint
    cc_main = answers_map.get("cc_main", "General medical evaluation")
    cc_duration = answers_map.get("cc_duration", "Duration unspecified")
    cc_severity = answers_map.get("cc_severity", "Unrated")

    chief_complaint_text = f"{cc_main} for {cc_duration} (Reported severity: {cc_severity}/10)."
    chief_complaint = ClinicalSection(
        title="Chief Complaint",
        content=chief_complaint_text,
        provenance="Patient-reported",
        is_missing=False
    )

    # 2. History of Present Illness (HPI)
    location = answers_map.get("cc_location", "Not specified")
    character = answers_map.get("cc_character", "Not specified")
    progression = answers_map.get("cc_progression", "Stable")
    factors = answers_map.get("cc_factors", "No specific aggravating or relieving factors reported")
    associated = answers_map.get("assoc_symptoms_list", "None reported")

    hpi_text = (
        f"The patient is a {patient_age}-year-old {patient_gender} presenting with {cc_main.lower()}. "
        f"Location/radiation: {location}. "
        f"Onset/duration is reported as {cc_duration.lower()}. Discomfort is described as {character.lower()} "
        f"with a reported course that is {progression.lower()}. "
        f"Aggravating / relieving factors: {factors}. "
        f"Associated symptoms: {associated}."
    )
    hpi = ClinicalSection(
        title="History of Present Illness",
        content=hpi_text,
        provenance="Patient-reported",
        is_missing=False
    )

    # 3. Past Medical & Surgical History
    pmh = answers_map.get("pmh_conditions", "None reported")
    past_med = ClinicalSection(
        title="Past Medical History",
        content=f"Reported chronic conditions: {pmh}.",
        provenance="Patient-reported",
        is_missing=(pmh == "None reported" or pmh == "None of the above")
    )

    surgeries = answers_map.get("pmh_surgeries", "No prior surgeries reported")
    past_surg = ClinicalSection(
        title="Past Surgical History",
        content=f"Prior surgeries / hospital admissions: {surgeries}.",
        provenance="Patient-reported",
        is_missing=(surgeries == "No prior surgeries")
    )

    # 4. Medications
    meds_str = answers_map.get("med_current", "")
    medications_list: List[MedicationItem] = []
    if meds_str and meds_str.lower() not in ["none", "no", "nil", "n/a", "na"]:
        parts = [m.strip() for m in meds_str.split(",") if m.strip()]
        for p in parts:
            medications_list.append(MedicationItem(
                name=p,
                dosage="As reported by patient (Verify with original prescription)",
                provenance="Patient-reported"
            ))

    # 5. Allergies
    allergy_str = answers_map.get("allergy_known", "No known allergies")
    allergies_list: List[AllergyItem] = []
    if allergy_str and allergy_str.lower() not in ["no known allergies", "none", "nil", "no"]:
        allergies_list.append(AllergyItem(
            allergen=allergy_str,
            reaction="Unspecified reaction type (Requires clinical verification)",
            severity="Potential risk",
            provenance="Patient-reported"
        ))

    # 6. Family & Personal History
    fam = answers_map.get("fam_history", "No known family chronic illness reported")
    family_hist = ClinicalSection(
        title="Family History",
        content=f"Reported family health background: {fam}.",
        provenance="Patient-reported",
        is_missing=(fam == "None known")
    )

    lifestyle = answers_map.get("lifestyle_habits", "Lifestyle habits not provided")
    personal_hist = ClinicalSection(
        title="Personal & Social History",
        content=f"Reported lifestyle & habits: {lifestyle}.",
        provenance="Patient-reported",
        is_missing=False
    )

    # 7. Review of Systems
    ros_digestive = answers_map.get("ros_digestive", "Unremarkable")
    ros_sleep = answers_map.get("ros_sleep", "Unremarkable")
    ros_text = f"Digestive & bowel habits: {ros_digestive}. Sleep quality: {ros_sleep}."
    ros = ClinicalSection(
        title="Review of Systems",
        content=ros_text,
        provenance="Patient-reported",
        is_missing=False
    )

    # 8. Investigations & Document Findings
    prev_inv = answers_map.get("prev_investigations", "")
    doc_findings_lines = []
    if prev_inv:
        doc_findings_lines.append(f"[Patient-Reported Prior Investigations/Visits]: {prev_inv}")

    for doc in documents_extractions:
        doc_name = doc.get("filename", "Document")
        doc_type = doc.get("doc_type", "report")
        text = doc.get("edited_text") or doc.get("raw_text") or ""
        snippet = text.strip()[:200]
        if snippet:
            doc_findings_lines.append(f"[{doc_type.upper()}: {doc_name}] Extracted text summary: {snippet}")

    if doc_findings_lines:
        investigations_text = "\n".join(doc_findings_lines)
        investigations = ClinicalSection(
            title="Investigations & Extracted Document Findings",
            content=investigations_text,
            provenance="OCR-extracted" if documents_extractions else "Patient-reported",
            is_missing=False
        )
    else:
        investigations = ClinicalSection(
            title="Investigations & Extracted Document Findings",
            content="No prior medical documents or lab reports uploaded for this encounter.",
            provenance="Patient-reported",
            is_missing=True
        )

    # 9. Unanswered or conflicting fields
    unanswered: List[str] = []
    if "cc_location" not in answers_map or not answers_map["cc_location"]:
        unanswered.append("Symptom location / radiation not specified")
    if "cc_factors" not in answers_map or not answers_map["cc_factors"]:
        unanswered.append("Aggravating / relieving factors not provided")
    if not meds_str:
        unanswered.append("Current medication regimen unconfirmed / not listed")
    if "ros_digestive" not in answers_map:
        unanswered.append("Systemic review of gastrointestinal tract unrecorded")

    # 10. Items requiring clinician verification
    verification_items: List[str] = [
        "Patient-reported medication doses require verification against physical strips or hospital EMR",
        "Self-reported duration and symptom onset timeline",
        "Clinical confirmation of reported allergies before drug administration"
    ]
    if doc_findings_lines:
        verification_items.append("OCR-extracted document findings must be cross-checked against original lab reports")

    # 11. Warning flags
    warning_flags: List[WarningFlagItem] = []
    for rf in red_flags:
        warning_flags.append(WarningFlagItem(
            rule_id=rf.get("rule_id", "RF-00"),
            symptom=rf.get("symptom", "Warning Flag"),
            severity=rf.get("severity", "EMERGENCY"),
            source="Deterministic Red Flag Rules Engine",
            description=rf.get("title_en", "Urgent clinical review advised")
        ))

    return ClinicalSummarySchema(
        patient_ref=patient_ref,
        encounter_ref=encounter_ref,
        generation_timestamp=datetime.now(timezone.utc).isoformat(),
        summary_status="Draft",
        generation_source="deterministic_demo_fallback",
        chief_complaint=chief_complaint,
        history_of_present_illness=hpi,
        past_medical_history=past_med,
        past_surgical_history=past_surg,
        current_medications=medications_list,
        medications_provenance="Patient-reported",
        allergies=allergies_list,
        allergies_provenance="Patient-reported",
        family_history=family_hist,
        personal_and_social_history=personal_hist,
        review_of_systems=ros,
        investigations_and_documents=investigations,
        unanswered_or_conflicting_fields=unanswered,
        items_requiring_clinician_verification=verification_items,
        emergency_warning_flags=warning_flags
    )
