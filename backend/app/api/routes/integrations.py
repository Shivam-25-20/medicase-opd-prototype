"""External integration status endpoints (all honestly marked Not Connected)."""

from fastapi import APIRouter

from app.db.base import utc_now
from app.integrations.adapters import get_integration_status_report
from app.schemas.common import ApiResponse, MetaInfo
from app.schemas.health import IntegrationStatusResponse


router = APIRouter(prefix="/integrations", tags=["Integrations"])


@router.get("/status", response_model=ApiResponse[IntegrationStatusResponse])
def get_integrations_status() -> ApiResponse[IntegrationStatusResponse]:
    """Return honest connection status for external hospital and ABDM integrations."""
    return ApiResponse[IntegrationStatusResponse](
        message="Integration status report",
        data=get_integration_status_report(),
        meta=MetaInfo(timestamp=utc_now()),
    )
