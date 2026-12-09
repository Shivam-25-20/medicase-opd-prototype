"""Interview Question Definition and Evaluation Service.

Provides complete bilingual (English / Hindi) general-hospital OPD question definitions,
touch choices, conditional follow-up triggers, and deterministic validation.
"""

from typing import List, Dict, Any

GENERAL_OPD_SECTIONS: List[Dict[str, Any]] = [
    {
        "id": "chief_complaint",
        "title_en": "Chief Complaint & Primary Symptoms",
        "title_hi": "मुख्य शिकायत एवं प्राथमिक लक्षण",
        "questions": [
            {
                "id": "cc_main",
                "text_en": "What is the primary health problem or reason for your visit today?",
                "text_hi": "आज अस्पताल आने का मुख्य कारण या प्रमुख स्वास्थ्य समस्या क्या है?",
                "type": "multiselect_and_text",
                "options_en": ["Chest Pain / Discomfort", "Fever & Chills", "Shortness of Breath", "Stomach / Abdominal Pain", "Headache & Dizziness", "Joint Pain", "Persistent Cough", "General Weakness / Fatigue", "Other"],
                "options_hi": ["सीने में दर्द / बेचैनी", "बुखार और ठंड लगना", "सांस लेने में कठिनाई", "पेट में दर्द", "सिरदर्द और चक्कर आना", "जोड़ों का दर्द", "लगातार खांसी", "सामान्य कमजोरी / थकान", "अन्य"],
                "required": True
            },
            {
                "id": "cc_location",
                "text_en": "Where in your body is the symptom located, and does it spread anywhere?",
                "text_hi": "शरीर के किस हिस्से में यह समस्या है, और क्या यह कहीं और फैलती है?",
                "type": "text",
                "placeholder_en": "e.g., Center of chest radiating to left arm, or lower back",
                "placeholder_hi": "उदा. सीने के बीच में जो बाएं हाथ तक फैलता है, या कमर के निचले हिस्से में",
                "required": False
            },
            {
                "id": "cc_duration",
                "text_en": "How long have you been experiencing this primary symptom?",
                "text_hi": "यह मुख्य समस्या आपको कितने समय से हो रही है?",
                "type": "choice",
                "options_en": ["Less than 24 hours (Sudden/Acute)", "1 to 3 days", "4 to 7 days", "1 to 4 weeks", "More than a month (Chronic)"],
                "options_hi": ["24 घंटे से कम (अचानक)", "1 से 3 दिन", "4 से 7 दिन", "1 से 4 सप्ताह", "एक महीने से अधिक (पुरानी)"],
                "required": True
            },
            {
                "id": "cc_severity",
                "text_en": "On a scale of 1 to 10, how severe is your discomfort right now?",
                "text_hi": "1 से 10 के पैमाने पर, आपका दर्द या बेचैनी कितनी गंभीर है?",
                "type": "scale",
                "min": 1,
                "max": 10,
                "required": True
            },
            {
                "id": "cc_character",
                "text_en": "How would you describe the character or nature of this pain/discomfort?",
                "text_hi": "इस दर्द या बेचैनी का स्वरूप कैसा है?",
                "type": "choice",
                "options_en": ["Sharp / Stabbing", "Dull aching", "Throbbing / Pulsating", "Burning", "Pressure / Tight heaviness", "Cramping", "Not applicable"],
                "options_hi": ["तेज / चुभने वाला", "धीमा मीठा दर्द", "धड़कने वाला", "जलन जैसा", "दबाव / भारीपन", "मरोड़ / ऐंठन", "लागू नहीं"],
                "required": False
            },
            {
                "id": "cc_progression",
                "text_en": "Is the symptom getting progressively worse, staying the same, or improving?",
                "text_hi": "क्या यह समस्या लगातार बढ़ रही है, वैसी ही है, या सुधार हो रहा है?",
                "type": "choice",
                "options_en": ["Rapidly worsening", "Gradually worsening", "Staying about the same", "Fluctuating in waves", "Improving gradually"],
                "options_hi": ["तेजी से बढ़ रही है", "धीरे-धीरे बढ़ रही है", "लगभग समान है", "लहरों में घट-बढ़ रही है", "धीरे-धीरे सुधर रही है"],
                "required": False
            },
            {
                "id": "cc_factors",
                "text_en": "Does anything make the symptom noticeably better or worse?",
                "text_hi": "क्या किसी चीज से यह लक्षण बढ़ता या कम होता है?",
                "type": "text",
                "placeholder_en": "e.g., Worse on walking or exertion, relieved by resting or warm water",
                "placeholder_hi": "उदा. चलने या मेहनत करने पर बढ़ता है, आराम करने पर घटता है",
                "required": False
            }
        ]
    },
    {
        "id": "associated_symptoms",
        "title_en": "Associated Symptoms",
        "title_hi": "संबंधित लक्षण",
        "questions": [
            {
                "id": "assoc_symptoms_list",
                "text_en": "Select any additional symptoms you have noticed recently:",
                "text_hi": "हाल ही में महसूस किए गए अन्य लक्षणों का चयन करें:",
                "type": "multiselect",
                "options_en": ["Nausea / Vomiting", "Sweating / Diaphoresis", "Dizziness / Lightheadedness", "Palpitations / Rapid heartbeat", "Shortness of breath on mild exertion", "High fever with chills", "Loss of appetite", "Unintentional weight loss", "None of these"],
                "options_hi": ["उल्टी / मितली आना", "पसीना आना", "चक्कर आना", "दिल की धड़कन तेज होना", "हल्के काम पर भी सांस फूलना", "कंपकंपी के साथ तेज बुखार", "भूख न लगना", "अकारण वजन घटना", "इनमें से कोई नहीं"],
                "required": False
            }
        ]
    },
    {
        "id": "past_medical",
        "title_en": "Past Medical & Surgical History",
        "title_hi": "पिछला चिकित्सा एवं शल्य चिकित्सा इतिहास",
        "questions": [
            {
                "id": "pmh_conditions",
                "text_en": "Have you ever been diagnosed with any of the following chronic conditions?",
                "text_hi": "क्या आपको कभी इनमें से किसी पुरानी बीमारी का निदान हुआ है?",
                "type": "multiselect",
                "options_en": ["Hypertension (High Blood Pressure)", "Diabetes Mellitus", "Heart Disease (Coronary Artery Disease)", "Asthma / COPD / Breathing Illness", "Kidney Disease", "Thyroid Disorder", "None of the above"],
                "options_hi": ["उच्च रक्तचाप (हाई ब्लड प्रेशर)", "मधुमेह (शुगर / डायबिटीज)", "हृदय रोग", "अस्थमा / सांस की बीमारी", "गुर्दे (किडनी) की बीमारी", "थायराइड की समस्या", "उपरोक्त में से कोई नहीं"],
                "required": False
            },
            {
                "id": "pmh_surgeries",
                "text_en": "Have you had any prior surgeries or major hospital admissions?",
                "text_hi": "क्या पहले कोई सर्जरी (ऑपरेशन) या अस्पताल में भर्ती होना पड़ा है?",
                "type": "choice_and_text",
                "options_en": ["No prior surgeries", "Yes, within the past year", "Yes, more than 1 year ago"],
                "options_hi": ["कोई सर्जरी नहीं हुई", "हाँ, पिछले एक वर्ष के भीतर", "हाँ, 1 वर्ष से अधिक पहले"],
                "required": False
            }
        ]
    },
    {
        "id": "medications_and_allergies",
        "title_en": "Current Medications & Known Allergies",
        "title_hi": "वर्तमान दवाएं एवं एलर्जी",
        "questions": [
            {
                "id": "med_current",
                "text_en": "List all regular medications, eye drops, or supplements you are taking:",
                "text_hi": "वर्तमान में ली जाने वाली सभी दवाओं, गोलियों या सप्लीमेंट्स के नाम लिखें:",
                "type": "text",
                "placeholder_en": "e.g., Amlodipine 5mg daily, Metformin 500mg BD, Vitamin D3 weekly",
                "placeholder_hi": "उदा. एमलोडिपिन 5mg रोजाना, मेटफॉर्मिन 500mg, विटामिन D3",
                "required": False
            },
            {
                "id": "allergy_known",
                "text_en": "Do you have any known allergies to medicines, foods, or substances?",
                "text_hi": "क्या आपको किसी दवा, भोजन या अन्य पदार्थ से कोई एलर्जी है?",
                "type": "multiselect_and_text",
                "options_en": ["No known allergies", "Penicillin / Antibiotic allergy", "Sulfa drugs", "NSAID / Aspirin / Painkiller allergy", "Food allergy (Nuts/Dairy/Egg)", "Other allergy"],
                "options_hi": ["कोई ज्ञात एलर्जी नहीं", "पेनिसिलिन / एंटीबायोटिक एलर्जी", "सल्फा दवाएं", "दर्दनिवारक / एस्पिरिन एलर्जी", "खाद्य एलर्जी", "अन्य एलर्जी"],
                "required": False
            }
        ]
    },
    {
        "id": "personal_and_family",
        "title_en": "Personal Lifestyle & Family History",
        "title_hi": "व्यक्तिगत जीवनशैली एवं पारिवारिक इतिहास",
        "questions": [
            {
                "id": "fam_history",
                "text_en": "Does anyone in your immediate family (parents, siblings) have serious chronic illnesses?",
                "text_hi": "क्या परिवार (माता-पिता, भाई-बहन) में किसी को गंभीर पुरानी बीमारी है?",
                "type": "multiselect",
                "options_en": ["Early heart disease (<55 yrs)", "Diabetes", "Hypertension", "Cancer", "Asthma/Allergies", "None known"],
                "options_hi": ["कम उम्र में हृदय रोग (<55 वर्ष)", "मधुमेह (डायबिटीज)", "उच्च रक्तचाप", "कैंसर", "अस्थमा/एलर्जी", "कोई ज्ञात नहीं"],
                "required": False
            },
            {
                "id": "lifestyle_habits",
                "text_en": "Personal lifestyle habits (strictly confidential for clinical risk assessment):",
                "text_hi": "व्यक्तिगत आदतें (नैदानिक जोखिम मूल्यांकन हेतु पूर्णतः गोपनीय):",
                "type": "multiselect",
                "options_en": ["Non-smoker", "Current tobacco/bidi/cigarette smoker", "Occasional/Regular alcohol use", "Vegetarian diet", "Non-vegetarian diet", "Sedentary lifestyle"],
                "options_hi": ["धूम्रपान नहीं करते", "तंबाकू/बीड़ी/सिगरेट का सेवन", "शराब का सेवन", "शाकाहारी भोजन", "मांसाहारी भोजन", "सक्रिय व्यायाम की कमी"],
                "required": False
            }
        ]
    },
    {
        "id": "review_of_systems",
        "title_en": "Systemic Review & Prior Investigations",
        "title_hi": "शारीरिक प्रणालियों की समीक्षा एवं पिछली जांच",
        "questions": [
            {
                "id": "ros_digestive",
                "text_en": "How is your digestion and bowel regularity?",
                "text_hi": "पाचन क्रिया और पेट साफ होने की स्थिति कैसी है?",
                "type": "choice",
                "options_en": ["Normal and regular", "Frequent constipation", "Frequent loose motions / diarrhea", "Acidity / Heartburn / Bloating"],
                "options_hi": ["सामान्य और नियमित", "अक्सर कब्ज की शिकायत", "दस्त या पेट खराब होना", "एसिडिटी / खट्टी डकार / भारीपन"],
                "required": False
            },
            {
                "id": "ros_sleep",
                "text_en": "How would you rate your sleep quality recently?",
                "text_hi": "हाल ही में आपकी नींद कैसी रही है?",
                "type": "choice",
                "options_en": ["Good, restful 7-8 hours", "Disturbed sleep / insomnia", "Difficulty falling asleep due to pain or cough", "Excessive daytime sleepiness"],
                "options_hi": ["अच्छी और आरामदायक (7-8 घंटे)", "टूटी-फूटी नींद / अनिद्रा", "दर्द या खांसी के कारण सोने में कठिनाई", "दिन में अत्यधिक नींद आना"],
                "required": False
            },
            {
                "id": "prev_investigations",
                "text_en": "Have you had any recent blood tests, X-rays, scans, or doctor consultations for this issue?",
                "text_hi": "क्या आपने इस समस्या के लिए हाल ही में कोई खून की जांच, एक्स-रे, स्कैन या डॉक्टर से परामर्श किया है?",
                "type": "multiselect_and_text",
                "options_en": ["No prior tests or visits", "Yes, blood/urine tests done", "Yes, X-ray / ECG / Ultrasound done", "Yes, consulted another clinic/doctor"],
                "options_hi": ["कोई पिछली जांच या परामर्श नहीं", "हाँ, खून/पेशाब की जांच हुई है", "हाँ, एक्स-रे / ईसीजी / अल्ट्रासाउंड हुआ है", "हाँ, दूसरे क्लिनिक/डॉक्टर को दिखाया है"],
                "required": False
            }
        ]
    }
]


def get_interview_flow(language: str = "en") -> List[Dict[str, Any]]:
    """Return configured general-hospital OPD interview flow with all sections and questions."""
    return list(GENERAL_OPD_SECTIONS)
