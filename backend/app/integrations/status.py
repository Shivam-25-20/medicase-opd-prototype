"""Integration status registry and adapter abstractions.

Explicit Demonstration Notice:
No real connections exist to ABDM, ABHA, National Health Authority (NHA),
or Hospital Information Systems (HIS). All entries report honest 'Not Connected' status.
"""

from typing import Dict, Any, List
from pydantic import BaseModel


class IntegrationModuleStatus(BaseModel):
    id: str
    name: str
    category: str
    status: str  # Not connected, Not implemented, Demonstration only
    connected: bool = False
    details: str
    future_architecture_notes: str
    api_endpoint_spec: str


def get_all_integration_statuses() -> List[IntegrationModuleStatus]:
    return [
        IntegrationModuleStatus(
            id="abha_auth",
            name="Ayushman Bharat Health Account (ABHA) Authentication",
            category="Identity & Auth",
            status="Not connected — demonstration only",
            connected=False,
            details="Direct ABHA M1/M2 KYC/OTP verification is intentionally disconnected in this prototype. Synthetic IDs (e.g. SYN-P-XXXX) are used exclusively to protect real identities.",
            future_architecture_notes="Production requires NHA ABDM Sandbox onboarding, RSA-signed client assertion, and Gateway OAuth2 token exchange.",
            api_endpoint_spec="POST https://dev.abdm.gov.in/v0.5/users/auth/init (Demonstration dummy adapter only)"
        ),
        IntegrationModuleStatus(
            id="abdm_consent",
            name="ABDM Consent Manager & Health Information Exchange (HIP/HIU)",
            category="Health Data Exchange",
            status="Not connected — demonstration only",
            connected=False,
            details="Consent is captured locally using explicit in-app kiosk consent models. No external ABDM consent artifacts (M3) are requested or transmitted.",
            future_architecture_notes="Future integration requires acting as a registered Health Information Provider (HIP) and Health Information User (HIU) with Milestones 1, 2, and 3 certification.",
            api_endpoint_spec="POST /v0.5/consent-requests/init (Planned architecture)"
        ),
        IntegrationModuleStatus(
            id="his_emr",
            name="Hospital HIS / EMR Bidirectional Integration",
            category="Hospital Operations",
            status="Not connected — demonstration only",
            connected=False,
            details="MediCare operates in standalone kiosk mode. Records are not pushed into any live commercial hospital EMR (e.g. Cerner, Epic, Bahmni, or e-Hospital).",
            future_architecture_notes="Production adapter would map finalized summaries to HL7 v2 ADT/MDM messages or RESTful hospital queue feeds.",
            api_endpoint_spec="HL7 MLLP / REST / FHIR Gateway"
        ),
        IntegrationModuleStatus(
            id="fhir_r4",
            name="HL7 FHIR R4 Bundle Exchange",
            category="Interoperability",
            status="Not implemented — demonstration only",
            connected=False,
            details="Prototype data is currently persisted in normalized relational tables. FHIR Composition / DocumentReference generation is specified for Phase 2 roadmaps.",
            future_architecture_notes="Adapter interfaces can convert ClinicalSummarySchema into a FHIR R4 Composition, Patient, Condition, and MedicationStatement Bundle.",
            api_endpoint_spec="POST /fhir/R4/Bundle"
        ),
        IntegrationModuleStatus(
            id="dpdp_compliance",
            name="DPDP Act & Clinical Safety Production Certification",
            category="Compliance & Regulatory",
            status="Not completed — academic prototype only",
            connected=False,
            details="This software has NOT undergone clinical safety audits, IEC 62304 verification, or formal Data Protection Officer (DPO) security reviews.",
            future_architecture_notes="Requires comprehensive threat modeling, end-to-end encryption at rest (KMS), and certified clinical governance oversight.",
            api_endpoint_spec="Internal Security Governance Checklist"
        )
    ]

