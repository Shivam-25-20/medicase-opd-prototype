"""Deterministic demonstration vital-sign threshold rules (not validated clinical criteria)."""

from dataclasses import dataclass
import operator
from typing import Any, Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.seed_data import DEFAULT_APP_SETTINGS_SEED
from app.models.clinical import EncounterVital
from app.models.hospital import AppSetting


OPERATORS: dict[str, Callable[[float, float], bool]] = {
    "<": operator.lt,
    "<=": operator.le,
    ">": operator.gt,
    ">=": operator.ge,
}


@dataclass(frozen=True)
class VitalRuleMatch:
    """Matched demonstration vital-sign warning rule."""

    rule_id: str
    rule_version: str
    severity: str
    title: str
    title_hi: str | None
    matched_input: dict[str, Any]


def get_vital_warning_config(db: Session) -> dict[str, Any]:
    """Load configurable demonstration vital rules from AppSetting or seed defaults."""
    setting = db.scalar(select(AppSetting).where(AppSetting.key == "demo_vital_warning_rules"))
    if setting is not None and isinstance(setting.value_json, dict):
        return setting.value_json

    for item in DEFAULT_APP_SETTINGS_SEED:
        if item["key"] == "demo_vital_warning_rules":
            return dict(item["value_json"])
    return {"rule_version": "demo-vitals-v1", "is_demo_rule": True, "rules": []}


def evaluate_vital_warning_rules(db: Session, vital: EncounterVital) -> list[VitalRuleMatch]:
    """
    Evaluate configured demonstration threshold rules against recorded vital signs.

    Missing measurements are skipped and never fabricated. Absence of an alert
    must never be treated as confirmation that a patient is clinically safe.
    """
    cfg = get_vital_warning_config(db)
    rule_version = str(cfg.get("rule_version", "demo-vitals-v1"))
    rules = cfg.get("rules", [])

    matches: list[VitalRuleMatch] = []
    for rule in rules:
        metric = str(rule.get("metric", ""))
        op_key = str(rule.get("operator", ""))
        threshold = rule.get("threshold")
        comparator = OPERATORS.get(op_key)
        if not metric or comparator is None or threshold is None:
            continue

        measured_raw = getattr(vital, metric, None)
        if measured_raw is None:
            continue

        measured_val = float(measured_raw)
        threshold_val = float(threshold)
        if comparator(measured_val, threshold_val):
            matches.append(
                VitalRuleMatch(
                    rule_id=str(rule.get("rule_id", f"DEMO_{metric.upper()}")),
                    rule_version=rule_version,
                    severity=str(rule.get("severity", "high")),
                    title=str(rule.get("title", f"{metric} threshold triggered (Demo Rule)")),
                    title_hi=rule.get("title_hi"),
                    matched_input={
                        "vital_id": vital.id,
                        "metric": metric,
                        "measured_value": measured_raw,
                        "unit": rule.get("unit", ""),
                        "operator": op_key,
                        "threshold": threshold_val,
                    },
                )
            )

    return matches
