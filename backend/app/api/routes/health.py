"""Health check routes for local monitoring and deployment probes."""

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.base import utc_now
from app.db.session import check_database_connection, get_db
from app.schemas.common import ApiResponse, MetaInfo
from app.schemas.health import HealthStatusData


router = APIRouter(tags=["Health"])

ACADEMIC_DISCLAIMER = (
    "Educational prototype only. Not a validated clinical product or medical device. "
    "Uses synthetic patient data and never diagnoses or prescribes automatically."
)


def _build_health_payload(db: Session, settings: Settings) -> tuple[HealthStatusData, int]:
    db_ok = False
    try:
        db_ok = check_database_connection(db)
    except SQLAlchemyError:
        db_ok = False

    ai_mode = "gemini_configured" if settings.ai_enabled else "deterministic_demo_fallback"
    payload = HealthStatusData(
        status="healthy" if db_ok else "degraded",
        app_name=settings.APP_NAME,
        environment=settings.APP_ENV,
        database_connected=db_ok,
        ai_mode=ai_mode,
        academic_disclaimer=ACADEMIC_DISCLAIMER,
    )
    http_status = status.HTTP_200_OK if db_ok else status.HTTP_503_SERVICE_UNAVAILABLE
    return payload, http_status


@router.get("/health", response_model=ApiResponse[HealthStatusData])
def health_check(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> JSONResponse:
    """Verify API and database availability."""
    payload, http_status = _build_health_payload(db, settings)
    envelope = ApiResponse[HealthStatusData](
        success=payload.database_connected,
        message="Service healthy" if payload.database_connected else "Database unavailable",
        data=payload,
        meta=MetaInfo(timestamp=utc_now()),
    )
    return JSONResponse(status_code=http_status, content=envelope.model_dump(mode="json"))
