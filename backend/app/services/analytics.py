"""Database-backed administrative analytics queries without fabricated numbers."""

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.clinical import EncounterAIDraft, RedFlagEvent
from app.models.document import MedicalDocument
from app.models.hospital import Department
from app.models.patient import Appointment, Encounter, Patient
from app.schemas.phase8 import AnalyticsOverviewOut, DailyEncounterCount, DepartmentCountItem


def compute_analytics_overview(
    db: Session,
    *,
    start_date: date | None = None,
    end_date: date | None = None,
    department_id: int | None = None,
) -> AnalyticsOverviewOut:
    """Compute real operational counts and durations from database tables."""
    total_patients = int(db.scalar(select(func.count(Patient.id))) or 0)

    enc_stmt = select(Encounter)
    if start_date is not None:
        enc_stmt = enc_stmt.where(Encounter.service_date >= start_date)
    if end_date is not None:
        enc_stmt = enc_stmt.where(Encounter.service_date <= end_date)
    if department_id is not None:
        enc_stmt = enc_stmt.where(Encounter.department_id == department_id)

    encounters = db.scalars(enc_stmt).all()
    enc_ids = [e.id for e in encounters]

    appt_stmt = select(func.count(Appointment.id))
    if department_id is not None:
        appt_stmt = appt_stmt.where(Appointment.department_id == department_id)
    if start_date is not None:
        appt_stmt = appt_stmt.where(func.date(Appointment.start_at) >= start_date)
    if end_date is not None:
        appt_stmt = appt_stmt.where(func.date(Appointment.start_at) <= end_date)
    appointments_count = int(db.scalar(appt_stmt) or 0)

    walk_in_count = sum(1 for e in encounters if e.encounter_type == "walk_in")
    completed_interviews = sum(1 for e in encounters if e.intake_completed_at is not None)
    in_progress_interviews = sum(
        1 for e in encounters if e.status == "kiosk_in_progress" and e.intake_completed_at is None
    )
    pending_doctor_reviews = sum(
        1
        for e in encounters
        if e.status in {"intake_completed", "triage_completed", "waiting_doctor", "called", "in_consultation"}
    )

    en_count = sum(1 for e in encounters if e.selected_language == "en")
    hi_count = sum(1 for e in encounters if e.selected_language == "hi")

    durations_min: list[float] = []
    for e in encounters:
        if e.intake_started_at is not None and e.intake_completed_at is not None:
            delta_s = (e.intake_completed_at - e.intake_started_at).total_seconds()
            if delta_s >= 0:
                durations_min.append(delta_s / 60.0)
    avg_minutes = round(sum(durations_min) / len(durations_min), 2) if durations_min else None

    # Department distribution
    depts = db.scalars(select(Department).where(Department.is_active.is_(True)).order_by(Department.name.asc())).all()
    dept_counts_map: dict[int, int] = {}
    for e in encounters:
        dept_counts_map[e.department_id] = dept_counts_map.get(e.department_id, 0) + 1
    dept_dist = [
        DepartmentCountItem(
            department_code=d.code,
            department_name=d.name,
            department_name_hi=d.name_hi,
            count=dept_counts_map.get(d.id, 0),
        )
        for d in depts
        if department_id is None or d.id == department_id
    ]

    # Daily volume
    by_day_map: dict[date, int] = {}
    for e in encounters:
        by_day_map[e.service_date] = by_day_map.get(e.service_date, 0) + 1
    encounters_by_day = [
        DailyEncounterCount(service_date=d, count=by_day_map[d])
        for d in sorted(by_day_map.keys())
    ]

    # Documents, active warnings, and AI drafts scoped to matching encounters
    ocr_breakdown = {"pending": 0, "processing": 0, "completed": 0, "failed": 0, "manual_only": 0}
    review_breakdown = {"draft": 0, "pending_review": 0, "reviewed": 0, "amended": 0}
    mode_breakdown = {"gemini_ai": 0, "deterministic_demo": 0}
    uploaded_documents_count = 0
    active_warnings_count = 0

    if enc_ids:
        docs = db.scalars(select(MedicalDocument).where(MedicalDocument.encounter_id.in_(enc_ids))).all()
        uploaded_documents_count = len(docs)
        for doc in docs:
            ocr_breakdown[doc.extraction_status] = ocr_breakdown.get(doc.extraction_status, 0) + 1

        active_warnings_count = int(
            db.scalar(
                select(func.count(RedFlagEvent.id)).where(
                    RedFlagEvent.encounter_id.in_(enc_ids),
                    RedFlagEvent.resolution_state.in_(["active", "escalated"]),
                )
            )
            or 0
        )

        drafts = db.scalars(select(EncounterAIDraft).where(EncounterAIDraft.encounter_id.in_(enc_ids))).all()
        for dr in drafts:
            review_breakdown[dr.review_status] = review_breakdown.get(dr.review_status, 0) + 1
            mode_breakdown[dr.generation_mode] = mode_breakdown.get(dr.generation_mode, 0) + 1

    return AnalyticsOverviewOut(
        sample_size_encounters=len(encounters),
        total_synthetic_patients=total_patients,
        total_encounters=len(encounters),
        appointments_count=appointments_count,
        walk_in_encounters_count=walk_in_count,
        completed_interviews_count=completed_interviews,
        in_progress_interviews_count=in_progress_interviews,
        pending_doctor_reviews_count=pending_doctor_reviews,
        uploaded_documents_count=uploaded_documents_count,
        ocr_status_breakdown=ocr_breakdown,
        active_warning_events_count=active_warnings_count,
        department_distribution=dept_dist,
        language_usage={"en": en_count, "hi": hi_count},
        average_interview_completion_minutes=avg_minutes,
        interview_completion_sample_size=len(durations_min),
        encounters_by_day=encounters_by_day,
        summary_review_status=review_breakdown,
        summary_generation_mode=mode_breakdown,
    )
