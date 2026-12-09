from collections import defaultdict
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import func
from backend.app.models.patient import Patient
from backend.app.models.encounter import Encounter
from backend.app.models.document import MedicalDocument
from backend.app.models.summary import ClinicalSummary
from backend.app.models.appointment import Appointment, AppointmentStatus
from backend.app.models.prescription import Prescription, PrescriptionStatus
from backend.app.schemas.analytics import (
    DashboardMetrics,
    TimeSeriesPoint,
    CategoryCount,
    AnalyticsResponse,
)


def compute_dashboard_analytics(db: Session) -> AnalyticsResponse:
    total_patients = db.query(Patient).count()
    total_encounters = db.query(Encounter).count()
    completed_interviews = db.query(Encounter).filter(Encounter.status == "completed").count()
    in_progress_interviews = db.query(Encounter).filter(Encounter.status == "in_progress").count()

    completion_rate = (
        round((completed_interviews / total_encounters) * 100.0, 1)
        if total_encounters > 0
        else 0.0
    )

    # Average completion time in minutes (safe from division by zero)
    completed_with_duration = (
        db.query(Encounter.duration_seconds)
        .filter(Encounter.status == "completed", Encounter.duration_seconds.isnot(None))
        .all()
    )
    if completed_with_duration:
        durations = [d[0] for d in completed_with_duration if d[0] is not None]
        avg_seconds = sum(durations) / len(durations) if durations else 0
        avg_minutes = round(avg_seconds / 60.0, 1)
    else:
        avg_minutes = 0.0

    total_docs = db.query(MedicalDocument).count()
    red_flag_encounters = db.query(Encounter).filter(Encounter.has_red_flags.is_(True)).count()
    
    draft_summaries = db.query(ClinicalSummary).filter(ClinicalSummary.status == "draft").count()
    reviewed_summaries = db.query(ClinicalSummary).filter(ClinicalSummary.status.in_(["reviewed", "amended"])).count()

    total_appointments = (
        db.query(Appointment)
        .filter(Appointment.status != AppointmentStatus.CANCELLED.value)
        .count()
    )
    total_rx_issued = db.query(Prescription).filter(Prescription.status == PrescriptionStatus.ISSUED.value).count()
    total_rx_draft = db.query(Prescription).filter(Prescription.status == PrescriptionStatus.DRAFT.value).count()

    metrics = DashboardMetrics(
        total_patients=total_patients,
        total_encounters=total_encounters,
        completed_interviews=completed_interviews,
        in_progress_interviews=in_progress_interviews,
        completion_rate_percentage=completion_rate,
        average_completion_time_minutes=avg_minutes,
        total_documents_uploaded=total_docs,
        encounters_with_warning_flags=red_flag_encounters,
        summaries_awaiting_review=draft_summaries,
        summaries_reviewed=reviewed_summaries,
        total_appointments=total_appointments,
        total_prescriptions_issued=total_rx_issued,
        total_prescriptions_draft=total_rx_draft,
    )

    # Encounters by day
    encounters = db.query(Encounter.started_at).all()
    day_counts = defaultdict(int)
    for (st,) in encounters:
        if st:
            day_str = st.strftime("%Y-%m-%d")
            day_counts[day_str] += 1
    
    sorted_days = sorted(day_counts.keys())
    timeseries = [TimeSeriesPoint(date=d, count=day_counts[d]) for d in sorted_days]
    if not timeseries:
        timeseries = [TimeSeriesPoint(date="Today", count=0)]

    # Language distribution
    lang_rows = db.query(Encounter.language, func.count(Encounter.id)).group_by(Encounter.language).all()
    languages: List[CategoryCount] = []
    for lang, cnt in lang_rows:
        label = "Hindi (हिन्दी)" if lang == "hi" else "English"
        pct = round((cnt / total_encounters) * 100.0, 1) if total_encounters > 0 else 0.0
        languages.append(CategoryCount(name=label, count=cnt, percentage=pct))

    # Document types distribution
    doc_rows = db.query(MedicalDocument.doc_type, func.count(MedicalDocument.id)).group_by(MedicalDocument.doc_type).all()
    doc_types: List[CategoryCount] = []
    for dtype, cnt in doc_rows:
        pct = round((cnt / total_docs) * 100.0, 1) if total_docs > 0 else 0.0
        doc_types.append(CategoryCount(name=dtype.replace("_", " ").title(), count=cnt, percentage=pct))

    # Summary status distribution
    total_summaries = db.query(ClinicalSummary).count()
    sum_rows = db.query(ClinicalSummary.status, func.count(ClinicalSummary.id)).group_by(ClinicalSummary.status).all()
    summary_dist: List[CategoryCount] = []
    for s_status, cnt in sum_rows:
        pct = round((cnt / total_summaries) * 100.0, 1) if total_summaries > 0 else 0.0
        summary_dist.append(CategoryCount(name=s_status.capitalize(), count=cnt, percentage=pct))

    # Red flag distribution
    red_flag_dist = [
        CategoryCount(name="Encounters with Warning Flags", count=red_flag_encounters, percentage=round((red_flag_encounters/max(total_encounters, 1))*100, 1)),
        CategoryCount(name="Standard Intake (No Warnings)", count=max(total_encounters - red_flag_encounters, 0), percentage=round(((total_encounters - red_flag_encounters)/max(total_encounters, 1))*100, 1))
    ]

    # Booking channels (Online vs Reception Desk)
    booking_rows = (
        db.query(Appointment.booking_channel, func.count(Appointment.id))
        .filter(Appointment.status != AppointmentStatus.CANCELLED.value)
        .group_by(Appointment.booking_channel)
        .all()
    )
    booking_dist: List[CategoryCount] = []
    for ch, cnt in booking_rows:
        label = "Online Patient Booking" if ch == "online" else "Reception Desk Walk-In"
        pct = round((cnt / total_appointments) * 100.0, 1) if total_appointments > 0 else 0.0
        booking_dist.append(CategoryCount(name=label, count=cnt, percentage=pct))

    # Intake channels (Hospital Kiosk Machine vs Online)
    intake_rows = db.query(Encounter.intake_channel, func.count(Encounter.id)).group_by(Encounter.intake_channel).all()
    intake_dist: List[CategoryCount] = []
    for ch, cnt in intake_rows:
        label = "Hospital Digital Machine" if ch == "kiosk_machine" else "Online Self-Intake"
        pct = round((cnt / total_encounters) * 100.0, 1) if total_encounters > 0 else 0.0
        intake_dist.append(CategoryCount(name=label, count=cnt, percentage=pct))

    # Prescription status distribution
    total_rx = total_rx_issued + total_rx_draft
    rx_dist: List[CategoryCount] = [
        CategoryCount(
            name="Issued & Locked Rx",
            count=total_rx_issued,
            percentage=round((total_rx_issued / total_rx) * 100.0, 1) if total_rx > 0 else 0.0,
        ),
        CategoryCount(
            name="Draft Rx",
            count=total_rx_draft,
            percentage=round((total_rx_draft / total_rx) * 100.0, 1) if total_rx > 0 else 0.0,
        ),
    ]

    return AnalyticsResponse(
        metrics=metrics,
        encounters_by_day=timeseries,
        language_distribution=languages,
        document_types_distribution=doc_types,
        summary_status_distribution=summary_dist,
        red_flag_symptoms_distribution=red_flag_dist,
        booking_channel_distribution=booking_dist,
        intake_channel_distribution=intake_dist,
        prescription_status_distribution=rx_dist,
    )

