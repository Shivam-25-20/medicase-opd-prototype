from fastapi import APIRouter
from backend.app.api.v1.endpoints import (
    admin,
    analytics,
    appointments,
    auth,
    consents,
    consultations,
    documents,
    encounters,
    health,
    integrations,
    interviews,
    kiosk,
    patients,
    prescriptions,
    reception,
    summaries,
)

api_router = APIRouter()

api_router.include_router(health.router, prefix="/health", tags=["System Health"])
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication & Profiles"])
api_router.include_router(admin.router, prefix="/admin", tags=["SuperAdmin Portal"])
api_router.include_router(appointments.router, prefix="/appointments", tags=["Doctors, Availability & Appointments"])
api_router.include_router(reception.router, prefix="/reception", tags=["Reception Desk & Kiosk Codes"])
api_router.include_router(kiosk.router, prefix="/kiosk", tags=["Hospital Digital Machine (Kiosk)"])
api_router.include_router(consultations.router, prefix="/consultations", tags=["Doctor Consultation Queue"])
api_router.include_router(prescriptions.router, prefix="/prescriptions", tags=["Digital Prescriptions & PDF"])
api_router.include_router(patients.router, prefix="/patients", tags=["Patients"])
api_router.include_router(encounters.router, prefix="/encounters", tags=["Encounters"])
api_router.include_router(consents.router, prefix="/consents", tags=["Consents"])
api_router.include_router(interviews.router, prefix="/interviews", tags=["Interviews"])
api_router.include_router(documents.router, prefix="/documents", tags=["Medical Documents & OCR"])
api_router.include_router(summaries.router, prefix="/summaries", tags=["Clinical Summaries & AI"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["Dashboard Analytics"])
api_router.include_router(integrations.router, prefix="/integrations", tags=["Integration Status"])
