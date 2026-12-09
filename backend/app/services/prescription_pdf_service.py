from datetime import datetime
import io
import os
import re
from typing import Optional
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from backend.app.models.prescription import Prescription

_UNICODE_FONT_NAME = "MediUnicode"
_UNICODE_FONT_CHECKED = False
_UNICODE_FONT_AVAILABLE = False


def _ensure_unicode_font() -> bool:
    global _UNICODE_FONT_CHECKED, _UNICODE_FONT_AVAILABLE
    if _UNICODE_FONT_CHECKED:
        return _UNICODE_FONT_AVAILABLE
    _UNICODE_FONT_CHECKED = True

    candidates = [
        (r"C:\Windows\Fonts\Nirmala.ttc", 0),
        (r"C:\Windows\Fonts\ARIALUNI.ttf", None),
        ("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf", None),
        ("/usr/share/fonts/truetype/freefont/FreeSans.ttf", None),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", None),
    ]
    for path, subfont_idx in candidates:
        if os.path.isfile(path):
            try:
                if subfont_idx is not None:
                    pdfmetrics.registerFont(TTFont(_UNICODE_FONT_NAME, path, subfontIndex=subfont_idx))
                else:
                    pdfmetrics.registerFont(TTFont(_UNICODE_FONT_NAME, path))
                _UNICODE_FONT_AVAILABLE = True
                return True
            except Exception:
                continue
    return False


def _safe(text: str | None, fallback: str = "-") -> str:
    val = (text or "").strip()
    escaped = escape(val) if val else escape(fallback)
    if _ensure_unicode_font():
        return re.sub(
            r"([^\x00-\xff]+)",
            lambda m: f'<font name="{_UNICODE_FONT_NAME}">{m.group(1)}</font>',
            escaped,
        )
    return escaped


def generate_prescription_pdf_bytes(rx: Prescription) -> bytes:
    """Render an official academic-prototype OPD Digital Prescription PDF using ReportLab."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=32,
        bottomMargin=32,
    )

    styles = getSampleStyleSheet()
    teal = colors.HexColor("#0f766e")
    navy = colors.HexColor("#0f172a")
    slate = colors.HexColor("#334155")
    border = colors.HexColor("#cbd5e1")
    bg_soft = colors.HexColor("#f8fafc")
    warn_bg = colors.HexColor("#fef3c7")
    warn_text = colors.HexColor("#92400e")

    title_style = ParagraphStyle(
        "RxTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        textColor=teal,
        alignment=1,
    )
    subtitle_style = ParagraphStyle(
        "RxSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9.5,
        leading=13,
        textColor=navy,
        alignment=1,
    )
    disclaimer_style = ParagraphStyle(
        "RxDisclaimer",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=11,
        textColor=warn_text,
        alignment=1,
    )
    section_style = ParagraphStyle(
        "RxSection",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=10.5,
        leading=14,
        textColor=teal,
        spaceBefore=6,
        spaceAfter=4,
    )
    bold_cell = ParagraphStyle(
        "RxBoldCell",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9,
        leading=12,
        textColor=navy,
    )
    reg_cell = ParagraphStyle(
        "RxRegCell",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=slate,
    )
    table_hdr = ParagraphStyle(
        "RxTableHdr",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=11,
        textColor=colors.white,
    )

    appt = rx.appointment
    doctor = rx.doctor
    patient = rx.patient
    issued_str = (
        rx.issued_at.strftime("%d %b %Y, %I:%M %p UTC")
        if rx.issued_at
        else datetime.now().strftime("%d %b %Y")
    )

    story = []

    # Academic safety banner
    banner_tbl = Table(
        [
            [
                Paragraph(
                    "ACADEMIC DEMONSTRATION PROTOTYPE ONLY — SYNTHETIC RECORDS — NOT VALID FOR REAL CLINICAL DISPENSING",
                    disclaimer_style,
                )
            ]
        ],
        colWidths=[523],
    )
    banner_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), warn_bg),
                ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#f59e0b")),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(banner_tbl)
    story.append(Spacer(1, 10))

    story.append(Paragraph("MediCare Integrated OPD", title_style))
    story.append(Paragraph("DIGITAL PRESCRIPTION &amp; CONSULTATION RECORD", subtitle_style))
    story.append(Spacer(1, 8))
    story.append(HRFlowable(width="100%", thickness=1.5, color=teal, spaceAfter=8))

    # Prescription & Doctor metadata header table
    meta_rows = [
        [
            Paragraph(f"<b>Prescription No:</b> {_safe(rx.prescription_number)}", bold_cell),
            Paragraph(f"<b>Issued:</b> {_safe(issued_str)}", reg_cell),
        ],
        [
            Paragraph(
                f"<b>Appointment:</b> {_safe(appt.appointment_ref)} ({_safe(appt.token_number, 'OPD')})",
                reg_cell,
            ),
            Paragraph(
                f"<b>Status:</b> {_safe(rx.status.upper())} (Locked)"
                if rx.status == "issued"
                else f"<b>Status:</b> {_safe(rx.status.upper())}",
                reg_cell,
            ),
        ],
        [
            Paragraph(
                f"<b>Consulting Physician:</b> {_safe(doctor.user.full_name)} ({_safe(doctor.qualification)})",
                reg_cell,
            ),
            Paragraph(
                f"<b>Specialty / Room:</b> {_safe(doctor.specialty.name if doctor.specialty else 'General OPD')} • {_safe(doctor.room_number, 'OPD')}",
                reg_cell,
            ),
        ],
        [
            Paragraph(f"<b>Synthetic Patient:</b> {_safe(patient.full_name)} ({_safe(patient.patient_ref)})", bold_cell),
            Paragraph(
                f"<b>Demographics:</b> {patient.age} yrs • {_safe(patient.gender)} • Blood Group: {_safe(patient.blood_group, 'N/A')}",
                reg_cell,
            ),
        ],
    ]
    meta_tbl = Table(meta_rows, colWidths=[275, 248])
    meta_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), bg_soft),
                ("BOX", (0, 0), (-1, -1), 0.75, border),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, border),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(meta_tbl)
    story.append(Spacer(1, 10))

    # Clinician/Triage Recorded OPD Vitals (only shown when explicitly recorded)
    vitals = getattr(appt, "vitals", None)
    if vitals is not None:
        v_parts = []
        if vitals.systolic_bp and vitals.diastolic_bp:
            v_parts.append(f"<b>BP:</b> {vitals.systolic_bp}/{vitals.diastolic_bp} mmHg")
        if vitals.pulse_bpm:
            v_parts.append(f"<b>Pulse:</b> {vitals.pulse_bpm} bpm")
        if vitals.temperature_f:
            v_parts.append(f"<b>Temp:</b> {vitals.temperature_f} °F")
        if vitals.spo2_pct:
            v_parts.append(f"<b>SpO2:</b> {vitals.spo2_pct}%")
        if vitals.weight_kg:
            v_parts.append(f"<b>Weight:</b> {vitals.weight_kg} kg")
        if vitals.height_cm:
            v_parts.append(f"<b>Height:</b> {vitals.height_cm} cm")
        if vitals.respiratory_rate:
            v_parts.append(f"<b>RR:</b> {vitals.respiratory_rate}/min")
        if v_parts or vitals.clinical_note:
            story.append(Paragraph("Recorded OPD Vitals", section_style))
            vitals_line = " &nbsp;|&nbsp; ".join(v_parts)
            if vitals.clinical_note:
                prefix = "<br/>" if vitals_line else ""
                vitals_line += f"{prefix}<b>Triage Note:</b> {_safe(vitals.clinical_note)}"
            vitals_tbl = Table([[Paragraph(vitals_line, reg_cell)]], colWidths=[523])
            vitals_tbl.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, -1), bg_soft),
                        ("BOX", (0, 0), (-1, -1), 0.75, border),
                        ("TOPPADDING", (0, 0), (-1, -1), 6),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                        ("LEFTPADDING", (0, 0), (-1, -1), 8),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ]
                )
            )
            story.append(vitals_tbl)
            story.append(Spacer(1, 10))

    # Diagnosis section
    story.append(Paragraph("Clinical Impression / Diagnosis", section_style))
    diag_tbl = Table([[Paragraph(_safe(rx.diagnosis), reg_cell)]], colWidths=[523])
    diag_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.white),
                ("BOX", (0, 0), (-1, -1), 0.75, border),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(diag_tbl)
    story.append(Spacer(1, 10))

    # Prescribed Medications Table
    story.append(Paragraph("Rx — Prescribed Medications", section_style))
    med_rows = [
        [
            Paragraph("#", table_hdr),
            Paragraph("Medicine Name", table_hdr),
            Paragraph("Dosage", table_hdr),
            Paragraph("Frequency", table_hdr),
            Paragraph("Duration", table_hdr),
            Paragraph("Instructions", table_hdr),
        ]
    ]
    for i, item in enumerate(rx.items, start=1):
        med_rows.append(
            [
                Paragraph(str(i), bold_cell),
                Paragraph(_safe(item.medicine_name), bold_cell),
                Paragraph(_safe(item.dosage), reg_cell),
                Paragraph(_safe(item.frequency), reg_cell),
                Paragraph(_safe(item.duration), reg_cell),
                Paragraph(_safe(item.instructions, "As directed"), reg_cell),
            ]
        )

    med_tbl = Table(med_rows, colWidths=[24, 145, 72, 102, 65, 115])
    med_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), teal),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, bg_soft]),
                ("BOX", (0, 0), (-1, -1), 0.75, border),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, border),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(med_tbl)
    story.append(Spacer(1, 10))

    # Notes & Follow-up
    story.append(Paragraph("Advice, Precautions &amp; Follow-Up", section_style))
    follow_up_line = rx.follow_up_date.strftime("%d %b %Y") if rx.follow_up_date else "As advised by physician"
    advice_tbl = Table(
        [
            [Paragraph(f"<b>Physician Advice:</b> {_safe(rx.notes, 'No additional instructions recorded.')}", reg_cell)],
            [Paragraph(f"<b>Recommended Follow-Up Date:</b> {_safe(follow_up_line)}", reg_cell)],
        ],
        colWidths=[523],
    )
    advice_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), bg_soft),
                ("BOX", (0, 0), (-1, -1), 0.75, border),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, border),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(advice_tbl)
    story.append(Spacer(1, 18))

    story.append(HRFlowable(width="100%", thickness=0.75, color=border, spaceAfter=6))
    story.append(
        Paragraph(
            f"Demo Clinician Reg: {_safe(doctor.license_number)} • Digital Record Reference: {_safe(rx.prescription_number)}",
            ParagraphStyle(
                "RxFooter",
                parent=styles["Normal"],
                fontName="Helvetica",
                fontSize=8,
                leading=11,
                textColor=slate,
                alignment=1,
            ),
        )
    )

    doc.build(story)
    return buffer.getvalue()
