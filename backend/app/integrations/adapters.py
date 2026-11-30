"""Future adapter interfaces and explicit status catalog for external integrations."""

from typing import Protocol

from app.schemas.health import IntegrationItem, IntegrationStatusResponse


class ExternalHealthcareAdapter(Protocol):
    """Protocol defining future integration adapters without live claims."""

    integration_key: str

    def is_connected(self) -> bool:
        """Return whether a real verified connection is active."""
        ...


INTEGRATION_CATALOG: list[IntegrationItem] = [
    IntegrationItem(
        key="abha_auth",
        name="ABHA Authentication",
        status="Not Connected",
        label="Not Connected — Demonstration Only",
        notes="Placeholder interface only; no live ABHA identity or Aadhaar integration.",
    ),
    IntegrationItem(
        key="abdm_consent",
        name="ABDM Consent Exchange",
        status="Not Connected",
        label="Not Connected — Demonstration Only",
        notes="Local consent records are stored inside MediCase only.",
    ),
    IntegrationItem(
        key="abdm_records",
        name="ABDM Health Records",
        status="Not Connected",
        label="Not Connected — Demonstration Only",
        notes="No external HIP/HIU health record exchange is connected.",
    ),
    IntegrationItem(
        key="hospital_his",
        name="Hospital HIS/EMR",
        status="Not Connected",
        label="Not Connected — Demonstration Only",
        notes="Standalone educational OPD database; not linked to live hospital HIS/EMR.",
    ),
    IntegrationItem(
        key="fhir_exchange",
        name="FHIR Exchange",
        status="Not Implemented",
        label="Not Connected — Demonstration Only",
        notes="FHIR resource serialization is not implemented in this academic prototype.",
    ),
    IntegrationItem(
        key="production_security_review",
        name="Production Security Review",
        status="Not Completed",
        label="Not Connected — Demonstration Only",
        notes="Academic prototype; not reviewed or certified for clinical production deployment.",
    ),
]


def get_integration_status_report() -> IntegrationStatusResponse:
    """Return honest status report of all external integrations."""
    return IntegrationStatusResponse(
        disclaimer="Not Connected — Demonstration Only. Educational prototype using synthetic data.",
        items=INTEGRATION_CATALOG,
    )
