from backend.app.rules.red_flags import evaluate_answers_for_red_flags


def test_red_flag_chest_pain_trigger():
    answers = [
        {"question_id": "cc_main", "section": "chief_complaint", "answer_value": "Severe chest pain with breathing difficulty and sweating"},
        {"question_id": "cc_duration", "section": "chief_complaint", "answer_value": "Less than 24 hours"}
    ]
    result = evaluate_answers_for_red_flags(answers)
    assert result.has_red_flags is True
    assert len(result.alerts) >= 1
    assert any(a.rule_id == "RF-01" for a in result.alerts)
    # Check bilingual instructions exist
    alert = result.alerts[0]
    assert "CRITICAL WARNING" in alert.title_en
    assert "गंभीर चेतावनी" in alert.title_hi
    assert "112 / 108" in alert.action_en
    assert "112 / 108" in alert.action_hi


def test_red_flag_stroke_symptoms():
    answers = [
        {"question_id": "cc_main", "section": "chief_complaint", "answer_value": "Sudden facial drooping and slurred speech"}
    ]
    result = evaluate_answers_for_red_flags(answers)
    assert result.has_red_flags is True
    assert any(a.rule_id == "RF-03" for a in result.alerts)


def test_safe_symptoms_do_not_trigger():
    answers = [
        {"question_id": "cc_main", "section": "chief_complaint", "answer_value": "Mild joint pain in left knee for 3 weeks"},
        {"question_id": "cc_duration", "section": "chief_complaint", "answer_value": "1 to 4 weeks"}
    ]
    result = evaluate_answers_for_red_flags(answers)
    assert result.has_red_flags is False
    assert len(result.alerts) == 0

