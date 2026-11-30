"""Re-export all SQLAlchemy ORM models so Alembic discovers full metadata."""

from app.models.auth import AuditEvent, Role, User, UserSession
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
from app.models.document import DocumentExtraction, MedicalDocument
from app.models.hospital import AppSetting, Department, DoctorProfile, DoctorSchedule
from app.models.intake import IntakeTemplate, IntakeTemplateVersion, InterviewAnswer
from app.models.kiosk import Consent, KioskDevice, VisitCheckinCode
from app.models.patient import Appointment, Encounter, EncounterStatusHistory, OpdTokenSequence, Patient

__all__ = [
    "AllergenCatalog",
    "Allergy",
    "AppSetting",
    "Appointment",
    "AuditEvent",
    "ClinicalNote",
    "Consent",
    "Department",
    "DoctorProfile",
    "DoctorSchedule",
    "DocumentExtraction",
    "Encounter",
    "EncounterAIDraft",
    "EncounterStatusHistory",
    "EncounterVital",
    "IntakeTemplate",
    "IntakeTemplateVersion",
    "InterviewAnswer",
    "KioskDevice",
    "MedicalDocument",
    "MedicineIngredientMapping",
    "OpdTokenSequence",
    "Patient",
    "Prescription",
    "RedFlagEvent",
    "Role",
    "User",
    "UserSession",
    "VisitCheckinCode",
]
