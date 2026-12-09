from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from backend.app.config import settings
from backend.app.db.database import get_db
from backend.app.schemas.common import HealthStatus, APIResponse
from backend.app.services.gemini_client import is_gemini_configured

router = APIRouter()


@router.get("", response_model=APIResponse[HealthStatus])
def get_health_status(db: Session = Depends(get_db)):
    # Check database connectivity
    db_status = "connected"
    try:
        db.execute(text("SELECT 1"))
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"

    db_engine = (
        "SQLite (FK Enforced)"
        if settings.DATABASE_URL.startswith("sqlite")
        else "PostgreSQL (Managed)"
    )
    status_data = HealthStatus(
        status="healthy" if db_status == "connected" else "degraded",
        version="2.0.0",
        environment=settings.ENVIRONMENT,
        database=db_status,
        database_engine=db_engine,
        gemini_service_configured=is_gemini_configured(),
        gemini_model=settings.GEMINI_MODEL,
        timestamp=datetime.now(timezone.utc).isoformat()
    )
    return APIResponse(
        success=True,
        message="MediCare API is healthy and operational",
        data=status_data
    )

