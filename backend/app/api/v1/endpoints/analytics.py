from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.app.api.deps import require_roles
from backend.app.db.database import get_db
from backend.app.models.user import User, UserRole
from backend.app.schemas.common import APIResponse
from backend.app.schemas.analytics import AnalyticsResponse
from backend.app.services.analytics_service import compute_dashboard_analytics

router = APIRouter()


@router.get("/dashboard", response_model=APIResponse[AnalyticsResponse])
def get_analytics(
    _staff: User = Depends(require_roles([UserRole.DOCTOR.value, UserRole.SUPERADMIN.value])),
    db: Session = Depends(get_db),
):
    analytics_data = compute_dashboard_analytics(db)
    return APIResponse(
        success=True,
        message="Analytics computed successfully from local database records",
        data=analytics_data
    )

