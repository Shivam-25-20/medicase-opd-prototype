"""Shaping-capable bilingual (English + Devanagari Hindi) PDF export using fpdf2 and HarfBuzz."""

from pathlib import Path

from fpdf import FPDF
from sqlalchemy.orm import Session

from app.schemas.doctor import DoctorEncounterDetailOut


FONTS_DIR = Path(__file__).resolve().parents[1] / "assets" / "fonts"


def _safe_text(value: str | None, fallback: str = "-") -> str:
    if value is None:
        return fallback
    cleaned = str(value).strip()
    return cleaned if cleaned else fallback


def _mc(pdf: FPDF, h: float, text: str) -> None:
    """Render wrapped left-aligned multi-line text across the full effective page width."""
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(pdf.epw, h, text, align="L", new_x="LMARGIN", new_y="NEXT")


def generate_encounter_summary_pdf(db: Session, detail: DoctorEncounterDetailOut) -> bytes:
    """
    Generate a printable bilingual OPD encounter summary PDF with HarfBuzz Devanagari shaping.

    Never labels an unreviewed draft as a final clinical record.
    """
    _ = db
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)

    sans_reg = FONTS_DIR / "NotoSans-Regular.ttf"
    sans_bold = FONTS_DIR / "NotoSans-Bold.ttf"
    deva_reg = FONTS_DIR / "NotoSansDevanagari-Regular.ttf"
    deva_bold = FONTS_DIR / "NotoSansDevanagari-Bold.ttf"

    pdf.add_font("NotoSans", "", str(sans_reg))
    pdf.add_font("NotoSans", "B", str(sans_bold))
    pdf.add_font("NotoDeva", "", str(deva_reg))
    pdf.add_font("NotoDeva", "B", str(deva_bold))
    pdf.set_fallback_fonts(["NotoDeva"])
    pdf.set_text_shaping(use_shaping_engine=True)

    pdf.add_page()

    latest_note = detail.clinical_notes[0] if detail.clinical_notes else None
    latest_draft = detail.ai_drafts[0] if detail.ai_drafts else None
    is_signed_record = bool(latest_note and latest_note.is_signed)
    review_label = (
        f"DOCTOR-REVIEWED & SIGNED ({latest_note.status.upper()})"
        if is_signed_record and latest_note
        else "UNREVIEWED DRAFT — NOT A FINAL CLINICAL RECORD"
    )

    # Header
    pdf.set_font("NotoSans", "B", 15)
    pdf.set_text_color(15, 34, 61)
    _mc(pdf, 7, "MediCase General Hospital OPD — Encounter Summary")

    pdf.set_font("NotoSans", "B", 10)
    if is_signed_record:
        pdf.set_text_color(15, 118, 110)
    else:
        pdf.set_text_color(180, 83, 9)
    _mc(pdf, 6, f"Review Status: {review_label}")

    pdf.set_font("NotoSans", "", 8.5)
    pdf.set_text_color(71, 85, 105)
    _mc(
        pdf,
        4.5,
        "Academic Prototype Disclaimer: Educational demonstration using synthetic records only. "
        "Not a validated medical device. Does not automatically diagnose or prescribe.",
    )
    pdf.ln(3)

    # Patient & Encounter Metadata Table
    pdf.set_text_color(15, 23, 42)
    pdf.set_font("NotoSans", "B", 11)
    _mc(pdf, 6, "1. Visit & Synthetic Patient Reference")
    pdf.set_font("NotoSans", "", 9.5)
    pdf.set_x(pdf.l_margin)
    with pdf.table(col_widths=(48, 142), text_align="LEFT") as table:
        rows = [
            ("Synthetic Patient UHID", f"{detail.patient['uhid']} — {detail.patient['full_name']}"),
            ("Age / Sex", f"{detail.patient.get('age_years') or '-'} yrs / {detail.patient.get('sex') or '-'}"),
            ("Encounter / Token", f"{detail.encounter_code} (Token: {detail.token_display})"),
            ("Department", f"{detail.department_name} / {detail.department_name_hi}"),
            ("Encounter Date / Lang", f"{detail.service_date.isoformat()} | Language: {detail.selected_language}"),
        ]
        for k, v in rows:
            r = table.row()
            r.cell(k)
            r.cell(v)
    pdf.ln(3)

    # AI / Demo Draft Provenance Notice
    if latest_draft:
        draft_json = latest_draft.draft_content_json
        pdf.set_font("NotoSans", "B", 10)
        _mc(pdf, 6, f"Draft Provenance: {draft_json.get('generation_label', latest_draft.generation_mode)}")
        pdf.ln(1)

    # Clinical History (preserving Patient-reported vs Doctor-reviewed labels)
    pdf.set_font("NotoSans", "B", 11)
    _mc(pdf, 6, "2. Clinical History & Patient-Reported Intake")
    pdf.set_font("NotoSans", "", 9.5)
    if not detail.intake_answers:
        _mc(pdf, 5, "No intake interview answers recorded.")
    else:
        for ans in detail.intake_answers:
            val_text = ans.original_text
            if not val_text and ans.answer_value_json:
                sel = ans.answer_value_json.get("selected") or []
                ch = ans.answer_value_json.get("choice")
                val_text = ", ".join(sel) if sel else (str(ch) if ch else None)
            _mc(
                pdf,
                5,
                f"• [{ans.section} | Patient-reported | {ans.answer_state}] "
                f"{ans.question_label_snapshot}: {_safe_text(val_text)}",
            )
    pdf.ln(2)

    # Vitals Table
    pdf.set_font("NotoSans", "B", 11)
    _mc(pdf, 6, "3. Vital Signs (Staff-Recorded)")
    pdf.set_font("NotoSans", "", 9)
    if not detail.vitals:
        _mc(pdf, 5, "No vital signs recorded for this encounter.")
    else:
        pdf.set_x(pdf.l_margin)
        with pdf.table(col_widths=(38, 28, 22, 22, 22, 58), text_align="LEFT") as table:
            hdr = table.row()
            for col in ("Recorded At", "BP (mmHg)", "Pulse", "SpO2", "Temp (C)", "Observations / Source"):
                hdr.cell(col)
            for v in detail.vitals:
                r = table.row()
                r.cell(v.measured_at.strftime("%Y-%m-%d %H:%M"))
                bp = f"{v.systolic_bp or '-'}/{v.diastolic_bp or '-'}"
                r.cell(bp)
                r.cell(str(v.pulse_bpm or "-"))
                r.cell(f"{v.spo2_percent}%" if v.spo2_percent is not None else "-")
                r.cell(str(v.temperature_c or "-"))
                r.cell(_safe_text(v.nurse_observations, v.source))
    pdf.ln(3)

    # Warning Events
    pdf.set_font("NotoSans", "B", 11)
    _mc(pdf, 6, "4. Potential Warning Events (Demonstration Rules)")
    pdf.set_font("NotoSans", "", 9.5)
    if not detail.red_flag_events:
        _mc(pdf, 5, "No warning events triggered (absence of an alert does not confirm clinical safety).")
    else:
        for ev in detail.red_flag_events:
            title_line = ev.title if not ev.title_hi else f"{ev.title} / {ev.title_hi}"
            _mc(
                pdf,
                5,
                f"• [{ev.rule_id} | {ev.resolution_state}] {title_line}"
                + (f" — Note: {ev.override_reason}" if ev.override_reason else ""),
            )
    pdf.ln(2)

    # Document & OCR Findings
    pdf.set_font("NotoSans", "B", 11)
    _mc(pdf, 6, "5. Medical Document Findings (OCR-Extracted — Unverified Until Reviewed)")
    pdf.set_font("NotoSans", "", 9.5)
    if not detail.documents:
        _mc(pdf, 5, "No uploaded medical documents.")
    else:
        for doc in detail.documents:
            txt = None
            if doc.extraction:
                txt = doc.extraction.corrected_text or doc.extraction.raw_ocr_text
            _mc(
                pdf,
                5,
                f"• {doc.original_filename} ({doc.document_category}, status: {doc.extraction_status}): "
                f"{_safe_text(txt, 'No extracted text recorded')}",
            )
    pdf.ln(2)

    # Doctor Clinical Impression, Missing Info & Prescriptions
    pdf.set_font("NotoSans", "B", 11)
    _mc(pdf, 6, "6. Doctor Assessment, Follow-Up & Missing/Unverified Information")
    pdf.set_font("NotoSans", "", 9.5)
    if latest_note:
        _mc(pdf, 5, f"Clinical Impression (Doctor-reviewed): {_safe_text(latest_note.clinical_impression)}")
        _mc(pdf, 5, f"Examination Notes: {_safe_text(latest_note.examination_notes)}")
        _mc(pdf, 5, f"Advice & Plan: {_safe_text(latest_note.advice_and_plan)}")
        _mc(
            pdf,
            5,
            f"Follow-Up Date: {latest_note.follow_up_date.isoformat() if latest_note.follow_up_date else 'Not specified'}",
        )
        if latest_note.is_signed and latest_note.signed_at:
            _mc(
                pdf,
                5,
                f"Signed Timestamp: {latest_note.signed_at.isoformat()} (Version {latest_note.version_number})",
            )
    else:
        _mc(pdf, 5, "Doctor clinical note has not yet been authored or signed.")

    if latest_draft:
        missing = latest_draft.draft_content_json.get("unanswered_fields") or []
        verify = latest_draft.draft_content_json.get("items_requiring_doctor_verification") or []
        _mc(pdf, 5, f"Missing / Unanswered Fields: {', '.join(missing) if missing else 'None'}")
        _mc(pdf, 5, f"Items Requiring Verification: {'; '.join(verify) if verify else 'None'}")

    if detail.prescriptions:
        pdf.ln(2)
        pdf.set_font("NotoSans", "B", 11)
        _mc(pdf, 6, "7. Outpatient Prescriptions")
        pdf.set_font("NotoSans", "", 9.5)
        for rx in detail.prescriptions:
            meds_str = "; ".join(
                f"{m.get('medicine_name')} ({m.get('dosage')}, {m.get('frequency')}, {m.get('duration')})"
                for m in rx.medications_json
            )
            _mc(
                pdf,
                5,
                f"• {rx.prescription_number} [{rx.status}] — Allergy check: {rx.allergy_check_status} — "
                f"Medications: {_safe_text(meds_str)}",
            )

    return bytes(pdf.output())
