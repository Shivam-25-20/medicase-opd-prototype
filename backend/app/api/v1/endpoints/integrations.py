from typing import List
from fastapi import APIRouter
from backend.app.schemas.common import APIResponse
from backend.app.integrations.status import (
    IntegrationModuleStatus,
    get_all_integration_statuses,
)

router = APIRouter()


@router.get("/status", response_model=APIResponse[List[IntegrationModuleStatus]])
def get_integrations_status():
    statuses = get_all_integration_statuses()
    return APIResponse(
        success=True,
        message="Integration status registry retrieved (Explicitly demonstrates non-connected state)",
        data=statuses
    )

