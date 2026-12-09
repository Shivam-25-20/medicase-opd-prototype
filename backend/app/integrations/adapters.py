"""Adapter interfaces for external health systems.

Provides stub abstractions to cleanly illustrate future production architecture
without claiming live external network connectivity.
"""

from typing import Dict, Any, Optional
from pydantic import BaseModel


class ABHAAdapterInterface:
    @staticmethod
    def verify_abha_status(abha_id: str) -> Dict[str, Any]:
        """Demonstration stub: always returns simulated disconnected status."""
        return {
            "status": "DISCONNECTED",
            "message": "Live ABHA gateway is disconnected. Demonstration mode active.",
            "synthetic_abha_id": abha_id
        }


class FHIRAdapterInterface:
    @staticmethod
    def export_as_fhir_bundle(summary_data: Dict[str, Any]) -> Dict[str, Any]:
        """Demonstration stub: generates a simulated FHIR R4 Bundle structure."""
        return {
            "resourceType": "Bundle",
            "type": "document",
            "meta": {
                "tag": [{"code": "DEMO-SYNTHETIC", "display": "Academic Prototype Demonstration"}]
            },
            "entry": [
                {
                    "resource": {
                        "resourceType": "Composition",
                        "status": "preliminary",
                        "title": "Clinical Intake Summary (Demonstration)"
                    }
                }
            ]
        }

