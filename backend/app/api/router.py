"""Versioned API v1 router aggregation."""

from fastapi import APIRouter

from app.api.routes import (
    admin,
    analytics,
    auth,
    departments,
    doctor,
    documents,
    health,
    intake,
    integrations,
    kiosk,
    patients,
    public_queue,
    reception,
    triage,
)


api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(admin.router)
api_router.include_router(departments.router)
api_router.include_router(patients.router)
api_router.include_router(reception.router)
api_router.include_router(kiosk.router)
api_router.include_router(intake.router)
api_router.include_router(triage.router)
api_router.include_router(documents.router)
api_router.include_router(doctor.router)
api_router.include_router(public_queue.router)
api_router.include_router(analytics.router)
api_router.include_router(integrations.router)
