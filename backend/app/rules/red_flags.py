"""Deterministic Red Flag Emergency Rules Engine for MediCare.

Educational Prototype Disclaimer:
This rule engine is an academic demonstration and covers only a limited set of high-risk symptoms.
It is NOT a medical device, triage system, or certified emergency classifier.
Absence of triggered rules does NOT imply the patient is safe or clinically stable.
"""

from typing import List, Dict, Any
from backend.app.schemas.interview import RedFlagAlert, RedFlagEvaluationResult


# Configurable emergency rule definitions
EMERGENCY_RULES = [
    {
        "rule_id": "RF-01",
        "symptom": "Acute Chest Pain / Possible Cardiac Event",
        "severity": "EMERGENCY",
        "keywords": ["chest pain", "pressure in chest", "angina", "छाती में दर्द", "सीने में दर्द", "सीने में दबाव"],
        "co_symptoms": ["breathing difficulty", "shortness of breath", "sweating", "radiating to arm", "सांस लेने में कठिनाई", "पसीना आना"],
        "title_en": "CRITICAL WARNING: Possible Acute Cardiac Event",
        "title_hi": "गंभीर चेतावनी: संभावित तीव्र हृदय आपातकाल (सीने में दर्द)",
        "message_en": "You reported acute chest pain or pressure combined with shortness of breath or radiating discomfort. This can be a sign of a cardiac emergency.",
        "message_hi": "आपने सीने में गंभीर दर्द या दबाव के साथ सांस फूलने या दर्द फैलने की सूचना दी है। यह हृदय संबंधी आपात स्थिति का संकेत हो सकता है।",
        "action_en": "STOP USING THIS KIOSK IMMEDIATELY. Alert hospital triage staff or dial 112 / 108 for immediate emergency medical care.",
        "action_hi": "इस कियोस्क का उपयोग तुरंत बंद करें। अस्पताल आपातकालीन स्टाफ को तुरंत सूचित करें या 112 / 108 डायल करें।"
    },
    {
        "rule_id": "RF-02",
        "symptom": "Severe Respiratory Distress / Dyspnea at Rest",
        "severity": "EMERGENCY",
        "keywords": ["severe shortness of breath", "unable to breathe", "gasping", "सांस नहीं आ रही", "गंभीर सांस फूलना", "दम घुटना"],
        "co_symptoms": [],
        "title_en": "CRITICAL WARNING: Severe Respiratory Distress",
        "title_hi": "गंभीर चेतावनी: अत्यधिक सांस लेने में कठिनाई",
        "message_en": "You reported severe difficulty breathing or gasping for air at rest. This requires urgent airway and oxygen assessment.",
        "message_hi": "आपने आराम की स्थिति में भी सांस लेने में अत्यधिक कठिनाई या दम घुटने की सूचना दी है। इसके लिए तत्काल आपातकालीन देखभाल आवश्यक है।",
        "action_en": "Report to the emergency department or notify hospital nurses/doctors immediately.",
        "action_hi": "तुरंत आपातकालीन कक्ष में जाएं या अस्पताल के डॉक्टरों/नर्सों को सूचित करें।"
    },
    {
        "rule_id": "RF-03",
        "symptom": "Sudden Neurological Deficit / Stroke-like Symptoms (FAST)",
        "severity": "EMERGENCY",
        "keywords": ["facial drooping", "slurred speech", "sudden weakness", "arm weakness", "sudden numbness", "लकवा", "चेहरा टेढ़ा", "बोलने में लड़खड़ाहट"],
        "co_symptoms": [],
        "title_en": "CRITICAL WARNING: Acute Neurological Warning Signs (Stroke Signs)",
        "title_hi": "गंभीर चेतावनी: संभावित स्ट्रोक / पक्षाघात के लक्षण",
        "message_en": "You reported sudden weakness on one side, difficulty speaking, or facial asymmetry. Time-sensitive emergency evaluation is required.",
        "message_hi": "आपने अचानक कमजोरी, बोलने में कठिनाई या चेहरे में टेढ़ापन की सूचना दी है। समय-संवेदनशील आपातकालीन मूल्यांकन अत्यंत आवश्यक है।",
        "action_en": "Do not wait. Immediately contact the emergency department or call 112 / 108.",
        "action_hi": "प्रतीक्षा न करें। तुरंत आपातकालीन विभाग से संपर्क करें या 112 / 108 डायल करें।"
    },
    {
        "rule_id": "RF-04",
        "symptom": "Acute Hemorrhage / Hematemesis / Hemoptysis",
        "severity": "EMERGENCY",
        "keywords": ["vomiting blood", "coughing blood", "blood in vomit", "खून की उल्टी", "खांसी में खून", "खून बहना"],
        "co_symptoms": [],
        "title_en": "CRITICAL WARNING: Active Blood Loss / Bleeding",
        "title_hi": "गंभीर चेतावनी: उल्टी या खांसी में खून आना",
        "message_en": "Coughing up blood or vomiting blood requires immediate medical stabilization and diagnostic investigation.",
        "message_hi": "खांसी में खून आना या खून की उल्टी होना तत्काल चिकित्सीय हस्तक्षेप की मांग करता है।",
        "action_en": "Seek immediate evaluation by emergency clinical staff.",
        "action_hi": "तुरंत आपातकालीन कर्मचारियों से संपर्क करें।"
    },
    {
        "rule_id": "RF-05",
        "symptom": "Severe Anaphylaxis / Airway Compromise",
        "severity": "EMERGENCY",
        "keywords": ["throat swelling", "lip swelling", "difficulty swallowing and breathing", "गले में सूजन", "होंठ में सूजन", "गंभीर एलर्जी"],
        "co_symptoms": [],
        "title_en": "CRITICAL WARNING: Potential Severe Allergic Reaction (Anaphylaxis)",
        "title_hi": "गंभीर चेतावनी: तीव्र एलर्जिक प्रतिक्रिया (एनाफिलेक्सिस)",
        "message_en": "Swelling in the throat or lips with breathing difficulty is a potential airway emergency.",
        "message_hi": "सांस लेने में कठिनाई के साथ गले या होंठों में सूजन वायुमार्ग आपातकाल हो सकती है।",
        "action_en": "Alert medical personnel immediately for emergency intervention.",
        "action_hi": "आपातकालीन हस्तक्षेप के लिए तुरंत चिकित्सा कर्मियों को सचेत करें।"
    }
]


def evaluate_answers_for_red_flags(answers: List[Dict[str, Any]]) -> RedFlagEvaluationResult:
    """Evaluate interview answers against the deterministic emergency rules.
    
    Operates strictly deterministically without relying on external AI.
    """
    triggered_alerts: List[RedFlagAlert] = []
    
    # Collect all text and answer representations into a searchable corpus
    corpus_items = []
    for ans in answers:
        q_id = ans.get("question_id", "")
        val = str(ans.get("answer_value", "")).lower()
        sec = ans.get("section", "")
        corpus_items.append({"q_id": q_id, "val": val, "section": sec})
    
    full_text = " ".join([item["val"] for item in corpus_items])

    for rule in EMERGENCY_RULES:
        # Check primary keywords
        keyword_matched = None
        source_qid = ""
        matched_snippet = ""
        
        for kw in rule["keywords"]:
            if kw.lower() in full_text:
                keyword_matched = kw
                # Identify specific question source
                for item in corpus_items:
                    if kw.lower() in item["val"]:
                        source_qid = item["q_id"]
                        matched_snippet = item["val"][:120]
                        break
                break

        if keyword_matched:
            # Check co-symptoms if rule requires them
            co_symptoms = rule.get("co_symptoms", [])
            if co_symptoms:
                co_matched = any(cosym.lower() in full_text for cosym in co_symptoms)
                if not co_matched:
                    continue  # Rule required co-symptom, not triggered yet

            triggered_alerts.append(
                RedFlagAlert(
                    rule_id=rule["rule_id"],
                    severity=rule["severity"],
                    symptom=rule["symptom"],
                    title_en=rule["title_en"],
                    title_hi=rule["title_hi"],
                    message_en=rule["message_en"],
                    message_hi=rule["message_hi"],
                    action_en=rule["action_en"],
                    action_hi=rule["action_hi"],
                    source_question_id=source_qid or "chief_complaint",
                    matched_value=matched_snippet or keyword_matched
                )
            )

    return RedFlagEvaluationResult(
        has_red_flags=len(triggered_alerts) > 0,
        alerts=triggered_alerts
    )

