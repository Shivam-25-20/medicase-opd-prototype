"""Structured reference catalogs and bilingual general-hospital intake templates."""

from typing import Any


ROLES_SEED: list[dict[str, str]] = [
    {"name": "patient", "description": "Patient accessing authorized check-in and own encounter workflow"},
    {"name": "receptionist", "description": "OPD reception staff managing registration, appointments, and tokens"},
    {"name": "triage_nurse", "description": "Triage nurse recording vital signs and reviewing risk indicators"},
    {"name": "doctor", "description": "OPD physician reviewing intake, notes, and issuing prescriptions"},
    {"name": "admin", "description": "Hospital administrator configuring departments, users, templates, and rules"},
]


DEPARTMENTS_SEED: list[dict[str, Any]] = [
    {
        "code": "GEN_MED",
        "name": "General Medicine",
        "name_hi": "सामान्य चिकित्सा",
        "description": "Adult general outpatient evaluation for acute and chronic medical complaints.",
        "room_number": "OPD-101",
    },
    {
        "code": "ENT",
        "name": "ENT (Ear, Nose & Throat)",
        "name_hi": "कान, नाक एवं गला",
        "description": "Outpatient evaluation for ear, nasal, sinus, and throat complaints.",
        "room_number": "OPD-104",
    },
    {
        "code": "ORTHO",
        "name": "Orthopedics",
        "name_hi": "अस्थि रोग विभाग",
        "description": "Musculoskeletal pain, joint mobility, and injury outpatient assessment.",
        "room_number": "OPD-108",
    },
    {
        "code": "DERM",
        "name": "Dermatology",
        "name_hi": "चर्म रोग विभाग",
        "description": "Skin, hair, and nail outpatient consultations.",
        "room_number": "OPD-112",
    },
    {
        "code": "PEDS",
        "name": "Pediatrics",
        "name_hi": "बाल रोग विभाग",
        "description": "Outpatient consultation for infants, children, and adolescents.",
        "room_number": "OPD-115",
    },
]


COMMON_HISTORY_QUESTIONS: list[dict[str, Any]] = [
    {
        "key": "chief_complaint",
        "section": "present_illness",
        "type": "text",
        "required": True,
        "label_en": "What is your main health concern today?",
        "label_hi": "आज आपकी मुख्य स्वास्थ्य समस्या क्या है?",
    },
    {
        "key": "onset",
        "section": "present_illness",
        "type": "single_choice",
        "required": True,
        "label_en": "How did this problem start?",
        "label_hi": "यह समस्या कैसे शुरू हुई?",
        "options": [
            {"value": "sudden", "en": "Sudden", "hi": "अचानक"},
            {"value": "gradual", "en": "Gradual", "hi": "धीरे-धीरे"},
            {"value": "after_injury", "en": "After an injury", "hi": "चोट के बाद"},
            {"value": "unsure", "en": "Not sure", "hi": "निश्चित नहीं"},
        ],
    },
    {
        "key": "duration",
        "section": "present_illness",
        "type": "text_with_chips",
        "required": True,
        "label_en": "How long have you had these symptoms?",
        "label_hi": "आपको ये लक्षण कितने समय से हैं?",
        "chips": [
            {"value": "today", "en": "Started today", "hi": "आज से"},
            {"value": "1_3_days", "en": "1-3 days", "hi": "1-3 दिन"},
            {"value": "4_7_days", "en": "4-7 days", "hi": "4-7 दिन"},
            {"value": "1_4_weeks", "en": "1-4 weeks", "hi": "1-4 सप्ताह"},
            {"value": "over_1_month", "en": "More than 1 month", "hi": "1 महीने से अधिक"},
        ],
    },
    {
        "key": "severity",
        "section": "present_illness",
        "type": "single_choice",
        "required": False,
        "label_en": "How severe is the discomfort right now?",
        "label_hi": "अभी आपकी परेशानी कितनी गंभीर है?",
        "options": [
            {"value": "mild", "en": "Mild", "hi": "हल्की"},
            {"value": "moderate", "en": "Moderate", "hi": "मध्यम"},
            {"value": "severe", "en": "Severe", "hi": "गंभीर"},
        ],
    },
    {
        "key": "progression",
        "section": "present_illness",
        "type": "single_choice",
        "required": False,
        "label_en": "How has the problem changed over time?",
        "label_hi": "समय के साथ समस्या में क्या बदलाव आया है?",
        "options": [
            {"value": "worsening", "en": "Getting worse", "hi": "बढ़ रही है"},
            {"value": "same", "en": "Staying the same", "hi": "वैसी ही है"},
            {"value": "improving", "en": "Getting better", "hi": "सुधर रही है"},
            {"value": "intermittent", "en": "Comes and goes", "hi": "कभी कम कभी ज्यादा"},
        ],
    },
    {
        "key": "location_and_character",
        "section": "present_illness",
        "type": "text",
        "required": False,
        "label_en": "Where exactly is the discomfort and what does it feel like?",
        "label_hi": "तकलीफ ठीक किस हिस्से में है और यह कैसी महसूस होती है?",
    },
    {
        "key": "aggravating_factors",
        "section": "present_illness",
        "type": "text",
        "required": False,
        "label_en": "What makes the symptoms worse?",
        "label_hi": "किन चीजों से लक्षण बढ़ जाते हैं?",
    },
    {
        "key": "relieving_factors",
        "section": "present_illness",
        "type": "text",
        "required": False,
        "label_en": "What helps reduce the symptoms?",
        "label_hi": "किन चीजों से आराम मिलता है?",
    },
    {
        "key": "past_conditions",
        "section": "medical_history",
        "type": "multi_choice_with_text",
        "required": False,
        "label_en": "Do you have any existing medical conditions or past hospitalizations/surgeries?",
        "label_hi": "क्या आपको पहले से कोई बीमारी, अस्पताल में भर्ती या सर्जरी हुई है?",
        "chips": [
            {"value": "diabetes", "en": "Diabetes", "hi": "मधुमेह (डायबिटीज)"},
            {"value": "hypertension", "en": "High Blood Pressure", "hi": "उच्च रक्तचाप (बीपी)"},
            {"value": "asthma", "en": "Asthma / Breathing condition", "hi": "दमा / सांस की बीमारी"},
            {"value": "heart_disease", "en": "Heart condition", "hi": "हृदय रोग"},
            {"value": "thyroid", "en": "Thyroid disorder", "hi": "थायरॉयड"},
            {"value": "previous_surgery", "en": "Past surgery", "hi": "पूर्व सर्जरी"},
            {"value": "none_known", "en": "None reported", "hi": "कोई ज्ञात बीमारी नहीं"},
        ],
    },
    {
        "key": "current_medications",
        "section": "medical_history",
        "type": "text",
        "required": False,
        "label_en": "List any medicines (and doses if known) you are currently taking.",
        "label_hi": "आप वर्तमान में जो भी दवाएं (और खुराक यदि पता हो) ले रहे हैं, लिखें।",
    },
    {
        "key": "known_allergies",
        "section": "medical_history",
        "type": "text_with_chips",
        "required": False,
        "label_en": "Do you have any medicine, food, or other allergies and reactions?",
        "label_hi": "क्या आपको किसी दवा, भोजन या अन्य चीज से एलर्जी है?",
        "chips": [
            {"value": "penicillin", "en": "Penicillin / Antibiotics", "hi": "पेनिसिलिन / एंटीबायोटिक"},
            {"value": "painkillers", "en": "Painkillers (NSAIDs)", "hi": "दर्द निवारक दवाएं"},
            {"value": "sulfa", "en": "Sulfa drugs", "hi": "सल्फा दवाएं"},
            {"value": "no_known_allergies", "en": "No known allergies", "hi": "कोई ज्ञात एलर्जी नहीं"},
        ],
    },
    {
        "key": "family_and_personal_history",
        "section": "medical_history",
        "type": "text",
        "required": False,
        "label_en": "Any relevant family illnesses or lifestyle factors (e.g. smoking, alcohol, sleep)?",
        "label_hi": "परिवार में कोई प्रमुख बीमारी या जीवनशैली संबंधी जानकारी (धूम्रपान, नींद आदि)?",
    },
]


REVIEW_OF_SYSTEMS_QUESTIONS: list[dict[str, Any]] = [
    {
        "key": "ros_general",
        "section": "review_of_systems",
        "system": "general",
        "label_en": "General (unexplained weight loss, chills, night sweats)",
        "label_hi": "सामान्य (अकारण वजन घटना, कंपकंपी, रात में पसीना)",
    },
    {
        "key": "ros_cardiovascular",
        "section": "review_of_systems",
        "system": "cardiovascular",
        "label_en": "Cardiovascular (chest pain, palpitations, ankle swelling)",
        "label_hi": "हृदय एवं रक्तसंचार (सीने में दर्द, धड़कन तेज होना, पैरों में सूजन)",
    },
    {
        "key": "ros_respiratory",
        "section": "review_of_systems",
        "system": "respiratory",
        "label_en": "Respiratory (shortness of breath, wheezing, persistent cough)",
        "label_hi": "श्वसन तंत्र (सांस फूलना, घरघराहट, लगातार खांसी)",
    },
    {
        "key": "ros_gastrointestinal",
        "section": "review_of_systems",
        "system": "gastrointestinal",
        "label_en": "Gastrointestinal (nausea, vomiting, abdominal pain, diarrhea)",
        "label_hi": "पाचन तंत्र (मतली, उल्टी, पेट दर्द, दस्त)",
    },
    {
        "key": "ros_neurological",
        "section": "review_of_systems",
        "system": "neurological",
        "label_en": "Neurological (dizziness, fainting, sudden weakness, slurred speech)",
        "label_hi": "तंत्रिका तंत्र (चक्कर आना, बेहोशी, अचानक कमजोरी, बोलने में कठिनाई)",
    },
    {
        "key": "ros_musculoskeletal",
        "section": "review_of_systems",
        "system": "musculoskeletal",
        "label_en": "Musculoskeletal (joint pain, stiffness, muscle ache)",
        "label_hi": "मांसपेशियां एवं जोड़ (जोड़ों का दर्द, अकड़न, मांसपेशियों में दर्द)",
    },
    {
        "key": "ros_skin",
        "section": "review_of_systems",
        "system": "skin",
        "label_en": "Skin (new rash, hives, itching, skin lesions)",
        "label_hi": "त्वचा (दाने, पित्ती, खुजली, त्वचा पर घाव)",
    },
    {
        "key": "ros_genitourinary",
        "section": "review_of_systems",
        "system": "genitourinary",
        "label_en": "Genitourinary (burning urination, increased frequency, flank pain)",
        "label_hi": "मूत्र तंत्र (पेशाब में जलन, बार-बार पेशाब आना, कमर के किनारे दर्द)",
    },
]


DEPARTMENT_TEMPLATES_SEED: dict[str, dict[str, Any]] = {
    "GEN_MED": {
        "code": "TMPL_GEN_MED",
        "name": "General Medicine OPD Intake",
        "name_hi": "सामान्य चिकित्सा ओपीडी केस-टेकिंग",
        "specific_questions": [
            {
                "key": "gen_med_symptoms",
                "section": "department_specific",
                "type": "multi_choice_with_text",
                "label_en": "Select any symptoms you are experiencing:",
                "label_hi": "कृपया अपने वर्तमान लक्षण चुनें:",
                "chips": [
                    {"value": "fever", "en": "Fever", "hi": "बुखार"},
                    {"value": "cough", "en": "Cough", "hi": "खांसी"},
                    {"value": "headache", "en": "Headache", "hi": "सिरदर्द"},
                    {"value": "fatigue", "en": "Fatigue / Weakness", "hi": "थकान / कमजोरी"},
                    {"value": "body_pain", "en": "Body Pain", "hi": "शरीर दर्द"},
                    {"value": "chest_pain", "en": "Chest Pain", "hi": "सीने में दर्द"},
                    {"value": "breathing_difficulty", "en": "Breathing Difficulty", "hi": "सांस लेने में कठिनाई"},
                ],
            },
            {
                "key": "gen_med_fever_temp",
                "section": "department_specific",
                "type": "text",
                "conditional_on": {"question_key": "gen_med_symptoms", "includes": "fever"},
                "label_en": "If you measured your fever, what was the highest reading and pattern?",
                "label_hi": "यदि आपने बुखार नापा है, तो अधिकतम तापमान कितना था और बुखार कब आता है?",
            },
            {
                "key": "gen_med_chronic_check",
                "section": "department_specific",
                "type": "multi_choice_with_text",
                "label_en": "Have you been diagnosed with or monitored for diabetes or hypertension?",
                "label_hi": "क्या आपको मधुमेह (शुगर) या उच्च रक्तचाप (बीपी) की समस्या है?",
                "chips": [
                    {"value": "diabetes_history", "en": "Diabetes history", "hi": "मधुमेह का इतिहास"},
                    {"value": "hypertension_history", "en": "Hypertension history", "hi": "उच्च रक्तचाप का इतिहास"},
                    {"value": "neither", "en": "Neither known", "hi": "दोनों में से कोई नहीं"},
                ],
            },
        ],
    },
    "ENT": {
        "code": "TMPL_ENT",
        "name": "ENT OPD Intake",
        "name_hi": "ईएनटी (कान, नाक, गला) ओपीडी केस-टेकिंग",
        "specific_questions": [
            {
                "key": "ent_symptoms",
                "section": "department_specific",
                "type": "multi_choice_with_text",
                "label_en": "Select your ear, nose, or throat symptoms:",
                "label_hi": "अपने कान, नाक या गले से संबंधित लक्षण चुनें:",
                "chips": [
                    {"value": "ear_pain", "en": "Ear pain", "hi": "कान में दर्द"},
                    {"value": "hearing_difficulty", "en": "Hearing difficulty", "hi": "सुनने में कठिनाई"},
                    {"value": "nasal_blockage", "en": "Nasal blockage / discharge", "hi": "नाक बंद होना / बहना"},
                    {"value": "sore_throat", "en": "Sore throat", "hi": "गले में खराश या दर्द"},
                    {"value": "voice_changes", "en": "Voice changes / hoarseness", "hi": "आवाज में बदलाव / भारीपन"},
                ],
            },
            {
                "key": "ent_affected_side",
                "section": "department_specific",
                "type": "single_choice",
                "conditional_on": {"question_key": "ent_symptoms", "includes_any": ["ear_pain", "hearing_difficulty"]},
                "label_en": "Which ear is affected?",
                "label_hi": "कौन सा कान प्रभावित है?",
                "options": [
                    {"value": "left", "en": "Left ear", "hi": "बायां कान"},
                    {"value": "right", "en": "Right ear", "hi": "दायां कान"},
                    {"value": "both", "en": "Both ears", "hi": "दोनों कान"},
                ],
            },
        ],
    },
    "ORTHO": {
        "code": "TMPL_ORTHO",
        "name": "Orthopedics OPD Intake",
        "name_hi": "अस्थि रोग ओपीडी केस-टेकिंग",
        "specific_questions": [
            {
                "key": "ortho_pain_location",
                "section": "department_specific",
                "type": "multi_choice_with_text",
                "label_en": "Which joint or body region is painful or injured?",
                "label_hi": "किस जोड़ या शरीर के हिस्से में दर्द या चोट है?",
                "chips": [
                    {"value": "neck", "en": "Neck", "hi": "गर्दन"},
                    {"value": "shoulder", "en": "Shoulder", "hi": "कंधा"},
                    {"value": "lower_back", "en": "Lower back", "hi": "कमर / पीठ का निचला हिस्सा"},
                    {"value": "knee", "en": "Knee", "hi": "घुटना"},
                    {"value": "ankle_foot", "en": "Ankle / Foot", "hi": "टखना / पैर"},
                    {"value": "wrist_hand", "en": "Wrist / Hand", "hi": "कलाई / हाथ"},
                ],
            },
            {
                "key": "ortho_injury_details",
                "section": "department_specific",
                "type": "multi_choice_with_text",
                "label_en": "Describe injury mechanism and functional symptoms:",
                "label_hi": "चोट लगने का तरीका और संबंधित लक्षण चुनें:",
                "chips": [
                    {"value": "fall_trauma", "en": "Fall or trauma", "hi": "गिरना या चोट लगना"},
                    {"value": "swelling", "en": "Swelling", "hi": "सूजन"},
                    {"value": "movement_limitation", "en": "Movement limitation", "hi": "हिलने-डुलने में कठिनाई"},
                    {"value": "cannot_bear_weight", "en": "Unable to bear weight", "hi": "वजन उठाने / चलने में असमर्थ"},
                    {"value": "previous_ortho_surgery", "en": "Previous injury or surgery", "hi": "पुरानी चोट या सर्जरी"},
                ],
            },
        ],
    },
    "DERM": {
        "code": "TMPL_DERM",
        "name": "Dermatology OPD Intake",
        "name_hi": "चर्म रोग ओपीडी केस-टेकिंग",
        "specific_questions": [
            {
                "key": "derm_symptoms",
                "section": "department_specific",
                "type": "multi_choice_with_text",
                "label_en": "Select your skin symptoms and affected area:",
                "label_hi": "त्वचा के लक्षण और प्रभावित स्थान चुनें:",
                "chips": [
                    {"value": "rash", "en": "Rash / Redness", "hi": "चकत्ते / लालिमा"},
                    {"value": "itching", "en": "Itching", "hi": "खुजली"},
                    {"value": "scaling_dryness", "en": "Scaling / Dryness", "hi": "पपड़ी / रूखापन"},
                    {"value": "blisters_discharge", "en": "Blisters / Oozing", "hi": "छाले / रिसाव"},
                    {"value": "hair_nail_change", "en": "Hair or nail changes", "hi": "बाल या नाखून में बदलाव"},
                ],
            },
            {
                "key": "derm_affected_area_and_exposure",
                "section": "department_specific",
                "type": "text",
                "label_en": "Which body areas are affected, how has it spread, and any new soap, cosmetic, medicine, or sun exposure?",
                "label_hi": "शरीर के कौन से हिस्से प्रभावित हैं, यह कैसे फैला, और क्या किसी नए साबुन, क्रीम, दवा या धूप का संपर्क हुआ?",
            },
        ],
    },
    "PEDS": {
        "code": "TMPL_PEDS",
        "name": "Pediatrics OPD Intake",
        "name_hi": "बाल रोग ओपीडी केस-टेकिंग",
        "specific_questions": [
            {
                "key": "peds_guardian_info",
                "section": "department_specific",
                "type": "text",
                "required": True,
                "label_en": "Accompanying parent/guardian name and relationship to the child:",
                "label_hi": "साथ आए माता-पिता या अभिभावक का नाम और बच्चे से संबंध:",
            },
            {
                "key": "peds_symptoms",
                "section": "department_specific",
                "type": "multi_choice_with_text",
                "label_en": "Select symptoms observed in the child:",
                "label_hi": "बच्चे में देखे गए लक्षण चुनें:",
                "chips": [
                    {"value": "fever", "en": "Fever", "hi": "बुखार"},
                    {"value": "feeding_concerns", "en": "Poor feeding / reduced appetite", "hi": "दूध/भोजन कम लेना"},
                    {"value": "respiratory_symptoms", "en": "Cough / fast breathing", "hi": "खांसी / तेज सांस"},
                    {"value": "vomiting_diarrhea", "en": "Vomiting or loose stools", "hi": "उल्टी या दस्त"},
                    {"value": "lethargy", "en": "Unusual sleepiness / irritability", "hi": "अत्यधिक सुस्ती या चिड़चिड़ापन"},
                ],
            },
            {
                "key": "peds_birth_development",
                "section": "department_specific",
                "type": "text",
                "label_en": "Relevant birth, immunization, or developmental history (if applicable):",
                "label_hi": "जन्म, टीकाकरण या विकास से संबंधित कोई महत्वपूर्ण जानकारी (यदि लागू हो):",
            },
        ],
    },
}


ALLERGEN_CATALOG_SEED: list[dict[str, str]] = [
    {
        "code": "ALLERGEN_PENICILLIN",
        "name": "Penicillin / Beta-Lactam Antibiotics",
        "allergen_group": "penicillin_beta_lactam",
        "description": "Beta-lactam antibiotic allergy group (e.g. Penicillin, Amoxicillin, Ampicillin).",
    },
    {
        "code": "ALLERGEN_NSAID",
        "name": "NSAIDs (Non-Steroidal Anti-Inflammatory Drugs)",
        "allergen_group": "nsaid",
        "description": "Ibuprofen, Diclofenac, Aspirin, Naproxen class.",
    },
    {
        "code": "ALLERGEN_SULFA",
        "name": "Sulfonamide Antibiotics",
        "allergen_group": "sulfonamide",
        "description": "Sulfamethoxazole / Co-trimoxazole group.",
    },
    {
        "code": "ALLERGEN_MACROLIDE",
        "name": "Macrolide Antibiotics",
        "allergen_group": "macrolide",
        "description": "Azithromycin, Erythromycin, Clarithromycin group.",
    },
    {
        "code": "ALLERGEN_FLUOROQUINOLONE",
        "name": "Fluoroquinolone Antibiotics",
        "allergen_group": "fluoroquinolone",
        "description": "Ciprofloxacin, Levofloxacin, Ofloxacin group.",
    },
]


MEDICINE_MAPPINGS_SEED: list[dict[str, str | None]] = [
    {
        "medicine_name": "Amoxicillin 500mg",
        "generic_ingredient": "Amoxicillin",
        "allergen_code": "ALLERGEN_PENICILLIN",
        "allergen_group": "penicillin_beta_lactam",
        "notes": "Beta-lactam penicillin antibiotic.",
    },
    {
        "medicine_name": "Augmentin 625mg",
        "generic_ingredient": "Amoxicillin + Clavulanic Acid",
        "allergen_code": "ALLERGEN_PENICILLIN",
        "allergen_group": "penicillin_beta_lactam",
        "notes": "Contains amoxicillin (beta-lactam penicillin).",
    },
    {
        "medicine_name": "Ibuprofen 400mg",
        "generic_ingredient": "Ibuprofen",
        "allergen_code": "ALLERGEN_NSAID",
        "allergen_group": "nsaid",
        "notes": "Non-steroidal anti-inflammatory drug.",
    },
    {
        "medicine_name": "Diclofenac 50mg",
        "generic_ingredient": "Diclofenac Sodium",
        "allergen_code": "ALLERGEN_NSAID",
        "allergen_group": "nsaid",
        "notes": "Non-steroidal anti-inflammatory drug.",
    },
    {
        "medicine_name": "Co-trimoxazole DS",
        "generic_ingredient": "Sulfamethoxazole + Trimethoprim",
        "allergen_code": "ALLERGEN_SULFA",
        "allergen_group": "sulfonamide",
        "notes": "Contains sulfonamide antibiotic.",
    },
    {
        "medicine_name": "Azithromycin 500mg",
        "generic_ingredient": "Azithromycin",
        "allergen_code": "ALLERGEN_MACROLIDE",
        "allergen_group": "macrolide",
        "notes": "Macrolide antibiotic.",
    },
    {
        "medicine_name": "Ciprofloxacin 500mg",
        "generic_ingredient": "Ciprofloxacin",
        "allergen_code": "ALLERGEN_FLUOROQUINOLONE",
        "allergen_group": "fluoroquinolone",
        "notes": "Fluoroquinolone antibiotic.",
    },
    {
        "medicine_name": "Paracetamol 500mg",
        "generic_ingredient": "Paracetamol (Acetaminophen)",
        "allergen_code": None,
        "allergen_group": None,
        "notes": "Analgesic/antipyretic mapped in prototype catalog (no penicillin/NSAID/sulfa group).",
    },
    {
        "medicine_name": "Cetirizine 10mg",
        "generic_ingredient": "Cetirizine Hydrochloride",
        "allergen_code": None,
        "allergen_group": None,
        "notes": "Antihistamine mapped in prototype catalog.",
    },
    {
        "medicine_name": "Omeprazole 20mg",
        "generic_ingredient": "Omeprazole",
        "allergen_code": None,
        "allergen_group": None,
        "notes": "Proton pump inhibitor mapped in prototype catalog.",
    },
]


DEFAULT_APP_SETTINGS_SEED: list[dict[str, Any]] = [
    {
        "key": "demo_vital_warning_rules",
        "description": "Demonstration-only vital sign risk threshold rules (not validated clinical triage criteria).",
        "value_json": {
            "rule_version": "demo-vitals-v1",
            "is_demo_rule": True,
            "disclaimer": "Demonstration warning rules only. Require human clinical review.",
            "rules": [
                {"rule_id": "DEMO_LOW_SPO2", "metric": "spo2_percent", "operator": "<", "threshold": 92, "unit": "%", "severity": "high", "title": "SpO2 below 92% (Demo Rule)", "title_hi": "ऑक्सीजन स्तर (SpO2) 92% से कम (डेमो नियम)"},
                {"rule_id": "DEMO_LOW_SBP", "metric": "systolic_bp", "operator": "<", "threshold": 90, "unit": "mmHg", "severity": "high", "title": "Systolic BP below 90 mmHg (Demo Rule)", "title_hi": "सिस्टोलिक बीपी 90 mmHg से कम (डेमो नियम)"},
                {"rule_id": "DEMO_HIGH_SBP", "metric": "systolic_bp", "operator": ">", "threshold": 180, "unit": "mmHg", "severity": "high", "title": "Systolic BP above 180 mmHg (Demo Rule)", "title_hi": "सिस्टोलिक बीपी 180 mmHg से अधिक (डेमो नियम)"},
                {"rule_id": "DEMO_HIGH_PULSE", "metric": "pulse_bpm", "operator": ">", "threshold": 130, "unit": "bpm", "severity": "high", "title": "Pulse above 130 bpm (Demo Rule)", "title_hi": "नाड़ी गति 130 bpm से अधिक (डेमो नियम)"},
                {"rule_id": "DEMO_HIGH_TEMP", "metric": "temperature_c", "operator": ">=", "threshold": 39.5, "unit": "C", "severity": "moderate", "title": "Temperature >= 39.5°C (Demo Rule)", "title_hi": "शरीर का तापमान 39.5°C या अधिक (डेमो नियम)"},
            ],
        },
    },
    {
        "key": "demo_emergency_symptom_rules",
        "description": "Deterministic demonstration symptom warning rules independent of Gemini.",
        "value_json": {
            "rule_version": "demo-symptoms-v1",
            "is_demo_rule": True,
            "disclaimer": "MediCase is not an emergency service. Seek immediate in-person emergency evaluation.",
            "rules": [
                {
                    "rule_id": "DEMO_CHEST_PAIN_DYSPNEA",
                    "severity": "high",
                    "title": "Chest pain with breathing difficulty reported (Demo Warning)",
                    "title_hi": "सीने में दर्द और सांस लेने में कठिनाई की रिपोर्ट (डेमो चेतावनी)",
                },
                {
                    "rule_id": "DEMO_SEVERE_DYSPNEA",
                    "severity": "high",
                    "title": "Severe breathing difficulty reported (Demo Warning)",
                    "title_hi": "गंभीर सांस फूलने की समस्या की रिपोर्ट (डेमो चेतावनी)",
                },
                {
                    "rule_id": "DEMO_STROKE_LIKE",
                    "severity": "high",
                    "title": "Possible neurological warning symptoms reported (Demo Warning)",
                    "title_hi": "संभावित न्यूरोलॉजिकल चेतावनी लक्षणों की रिपोर्ट (डेमो चेतावनी)",
                },
            ],
        },
    },
    {
        "key": "public_queue_config",
        "description": "Public waiting-room queue display settings.",
        "value_json": {
            "refresh_seconds": 15,
            "show_doctor_name": True,
            "show_room_number": True,
        },
    },
]
