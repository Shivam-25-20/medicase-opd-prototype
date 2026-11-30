"""Administrative analytics endpoints backed by real SQLAlchemy aggregations."""

from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import CurrentActor, require_staff_roles
from app.db.base import utc_now
from app.db.session import get_db
from app.schemas.common import ApiResponse, MetaInfo
from app.schemas.phase8 import AnalyticsOverviewOut
from app.services.analytics import compute_analytics_overview


router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview", response_model=ApiResponse[AnalyticsOverviewOut])
def get_analytics_overview(
    start_date: date | None = None,
    end_date: date | None = None,
    department_id: int | None = None,
    _actor: CurrentActor = Depends(require_staff_roles("admin", "doctor")),
    db: Session = Depends(get_db),
) -> ApiResponse[AnalyticsOverviewOut]:
    """Compute real database operational analytics filtered by date range and department."""
    overview = compute_analytics_overview(
        db,
        start_date=start_date,
        end_date=end_date,
        department_id=department_id,
    )
    return ApiResponse[AnalyticsOverviewOut](
        message="Analytics overview computed",
        data=overview,
        meta=MetaInfo(timestamp=utc_now()),
    )
