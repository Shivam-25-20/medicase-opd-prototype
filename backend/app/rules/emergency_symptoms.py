"""Deterministic patient-reported emergency warning symptom rules (independent of AI/OCR)."""

from dataclasses import dataclass
from typing import Any

from app.models.intake import InterviewAnswer


EMERGENCY_RULE_VERSION = "demo-symptoms-v1"


@dataclass(frozen=True)
class EmergencyRuleMatch:
    """Matched deterministic warning indicator triggered by patient intake answers."""

    rule_id: str
    severity: str
    title: str
    title_hi: str
    matched_input: dict[str, Any]


def _extract_chips_and_text(answer: InterviewAnswer | None) -> tuple[set[str], str]:
    if answer is None:
        return set(), ""
    chips: set[str] = set()
    parts: list[str] = []
    if answer.original_text:
        parts.append(answer.original_text.lower())
    val = answer.answer_value_json
    if isinstance(val, dict):
        selected = val.get("selected") or val.get("chips") or []
        if isinstance(selected, list):
            chips.update(str(item).lower() for item in selected)
        choice = val.get("choice")
        if isinstance(choice, str):
            chips.add(choice.lower())
        text_val = val.get("text")
        if isinstance(text_val, str):
            parts.append(text_val.lower())
    elif isinstance(val, list):
        chips.update(str(item).lower() for item in val)
    elif isinstance(val, str):
        parts.append(val.lower())
    return chips, " ".join(parts)


def evaluate_emergency_symptom_rules(answers: list[InterviewAnswer]) -> list[EmergencyRuleMatch]:
    """
    Evaluate deterministic demonstration emergency symptom warning rules.

    Operates independently of Gemini and OCR. Never claims a patient is safe when
    no rule triggers.
    """
    by_key = {ans.question_key: ans for ans in answers}

    all_chips: set[str] = set()
    combined_text_parts: list[str] = []
    for ans in answers:
        if ans.answer_state in {"reported_absent", "not_asked", "not_provided", "unable_to_answer"}:
            continue
        c, t = _extract_chips_and_text(ans)
        all_chips.update(c)
        if t:
            combined_text_parts.append(t)

    combined_text = " ".join(combined_text_parts)
    severity_chips, _ = _extract_chips_and_text(by_key.get("severity"))
    is_severe = "severe" in severity_chips or "severe" in combined_text or "गंभीर" in combined_text

    has_chest_pain = (
        "chest_pain" in all_chips
        or "chest pain" in combined_text
        or "सीने में दर्द" in combined_text
    )
    has_breathing_diff = (
        "breathing_difficulty" in all_chips
        or "respiratory_symptoms" in all_chips
        or "shortness of breath" in combined_text
        or "breathing difficulty" in combined_text
        or "cannot breathe" in combined_text
        or "सांस लेने में कठिनाई" in combined_text
        or "सांस फूलना" in combined_text
    )
    has_stroke_like = any(
        phrase in combined_text
        for phrase in (
            "slurred speech",
            "facial droop",
            "face droop",
            "arm weakness",
            "one-sided weakness",
            "sudden weakness",
            "बोलने में कठिनाई",
            "अचानक कमजोरी",
            "चेहरे का टेढ़ापन",
        )
    )

    matches: list[EmergencyRuleMatch] = []

    if has_chest_pain and has_breathing_diff:
        matches.append(
            EmergencyRuleMatch(
                rule_id="DEMO_CHEST_PAIN_DYSPNEA",
                severity="high",
                title="Chest pain with breathing difficulty reported (Demo Warning)",
                title_hi="सीने में दर्द और सांस लेने में कठिनाई की रिपोर्ट (डेमो चेतावनी)",
                matched_input={
                    "trigger": "chest_pain_and_breathing_difficulty",
                    "chips": sorted(all_chips & {"chest_pain", "breathing_difficulty", "respiratory_symptoms"}),
                },
            )
        )
    elif has_breathing_diff and is_severe:
        matches.append(
            EmergencyRuleMatch(
                rule_id="DEMO_SEVERE_DYSPNEA",
                severity="high",
                title="Severe breathing difficulty reported (Demo Warning)",
                title_hi="गंभीर सांस लेने की कठिनाई की रिपोर्ट (डेमो चेतावनी)",
                matched_input={
                    "trigger": "severe_breathing_difficulty",
                    "severity": sorted(severity_chips),
                },
            )
        )

    if has_stroke_like:
        matches.append(
            EmergencyRuleMatch(
                rule_id="DEMO_STROKE_LIKE",
                severity="high",
                title="Possible stroke-like warning symptoms reported (Demo Warning)",
                title_hi="संभावित स्ट्रोक-जैसे चेतावनी लक्षणों की रिपोर्ट (डेमो चेतावनी)",
                matched_input={
                    "trigger": "stroke_like_warning_keywords",
                },
            )
        )

    return matches
