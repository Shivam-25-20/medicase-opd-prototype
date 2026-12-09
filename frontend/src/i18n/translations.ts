export type Language = 'en' | 'hi';

export interface Translations {
  appName: string;
  appSubtitle: string;
  disclaimerBanner: string;
  disclaimerDetail: string;
  nav: {
    home: string;
    kiosk: string;
    doctorDashboard: string;
    analytics: string;
    integrations: string;
    settings: string;
    newIntake: string;
  };
  consent: {
    title: string;
    subtitle: string;
    statementTitle: string;
    agreeCheckbox: string;
    proceedBtn: string;
    withdrawBtn: string;
    withdrawalNotice: string;
    statusGranted: string;
    statusWithdrawn: string;
  };
  registration: {
    title: string;
    subtitle: string;
    fullName: string;
    fullNamePlaceholder: string;
    age: string;
    agePlaceholder: string;
    gender: string;
    genderMale: string;
    genderFemale: string;
    genderOther: string;
    phone: string;
    phonePlaceholder: string;
    emergencyContact: string;
    emergencyPhone: string;
    preferredLanguage: string;
    startKioskBtn: string;
  };
  interview: {
    step: string;
    page: string;
    of: string;
    questions: string;
    nextBtn: string;
    nextGroupBtn: string;
    reviewBtn: string;
    prevBtn: string;
    finishBtn: string;
    speakQuestion: string;
    voiceInput: string;
    recording: string;
    hearing: string;
    voiceSupportedNote: string;
    manualInputFallback: string;
    selectOne: string;
    selectMultiple: string;
    typeHere: string;
    severityLabel: string;
    requiredBadge: string;
    reviewAnswersTitle: string;
    confirmSubmitBtn: string;
    editAnswer: string;
  };
  documents: {
    title: string;
    subtitle: string;
    dropzoneTitle: string;
    dropzoneHint: string;
    docTypeLabel: string;
    docTypes: {
      prescription: string;
      lab_report: string;
      discharge_summary: string;
      investigation_report: string;
      other: string;
    };
    uploadBtn: string;
    runningOcr: string;
    ocrConfidence: string;
    ocrCompleted: string;
    editOcrTitle: string;
    editOcrHint: string;
    saveEditBtn: string;
    skipBtn: string;
    proceedToSummaryBtn: string;
  };
  summary: {
    title: string;
    subtitle: string;
    sourceAi: string;
    sourceFallback: string;
    statusDraft: string;
    statusReviewed: string;
    statusAmended: string;
    provenanceLabel: string;
    verifiedByDoctor: string;
    doctorNotes: string;
    revisionsHistory: string;
    markReviewedBtn: string;
    printSummaryBtn: string;
    warningFlagsTitle: string;
    verificationItemsTitle: string;
    unansweredTitle: string;
  };
  emergency: {
    alertTitle: string;
    alertSubtitle: string;
    triageInstruction: string;
    callEmergency: string;
    dismissForDemo: string;
  };
  doctor: {
    title: string;
    subtitle: string;
    searchPlaceholder: string;
    filterAll: string;
    filterCompleted: string;
    filterInProgress: string;
    filterWarning: string;
    filterLanguage: string;
    patientRef: string;
    patientName: string;
    status: string;
    language: string;
    duration: string;
    redFlag: string;
    actions: string;
    viewDetails: string;
  };
  common: {
    loading: string;
    error: string;
    retry: string;
    save: string;
    cancel: string;
    confirm: string;
    syntheticNotice: string;
  };
  patientPortal: {
    portalTitle: string;
    appointmentsCountLabel: string;
    bookTitle: string;
    bookSubtitle: string;
    searchDoctorPlaceholder: string;
    allDepartments: string;
    consultationDate: string;
    availableSlots: string;
    noSlotsDate: string;
    reasonLabel: string;
    reasonPlaceholder: string;
    intakeChoiceLabel: string;
    optOnlineTitle: string;
    optOnlineDesc: string;
    optKioskTitle: string;
    optKioskDesc: string;
    confirmBookBtn: string;
    scheduledVisitsTitle: string;
    scheduledVisitsSubtitle: string;
    noBookingsYet: string;
    startOnlineBtn: string;
    resumeOnlineBtn: string;
    takeOnKioskBtn: string;
    reissueKioskBtn: string;
    viewSummaryBtn: string;
    prescriptionBtn: string;
    cancelVisitBtn: string;
    issuedRxTitle: string;
    noIssuedRx: string;
    kioskPassHeader: string;
    openKioskNowBtn: string;
    printPassBtn: string;
    singleUseCodeLabel: string;
  };
  reception: {
    title: string;
    subtitle: string;
    refreshQueue: string;
    findRegisterTitle: string;
    newWalkInBtn: string;
    backToSearchBtn: string;
    registerWalkInBtn: string;
    scheduleTitle: string;
    scheduleSubtitle: string;
    doctorLabel: string;
    visitDateLabel: string;
    availableSlotsLabel: string;
    noSlotsLabel: string;
    reasonLabel: string;
    generateSlipCheck: string;
    confirmBookSlipBtn: string;
    queueTitle: string;
    queueSubtitle: string;
    colTokenRef: string;
    colPatient: string;
    colDoctorRoom: string;
    colSchedule: string;
    colStatusIntake: string;
    colKioskCode: string;
    colActions: string;
    slipHeader: string;
    printSlipBtn: string;
    singleUseCodeTitle: string;
    slipFooterNote: string;
    printRxBtn: string;
    vitalsBtn: string;
    issueCodeBtn: string;
    reissueCodeBtn: string;
    revokeBtn: string;
  };
  prescription: {
    hospitalTitle: string;
    recordSubtitle: string;
    disclaimer: string;
    issuedLocked: string;
    draftBadge: string;
    patientHeading: string;
    doctorHeading: string;
    vitalsHeading: string;
    diagnosisHeading: string;
    medsHeading: string;
    colMedicine: string;
    colDosage: string;
    colFrequency: string;
    colDuration: string;
    colInstructions: string;
    adviceHeading: string;
    followUpHeading: string;
    backToPortal: string;
    printPageBtn: string;
    downloadPdfBtn: string;
  };
  queueBoard: {
    title: string;
    subtitle: string;
    privacyBanner: string;
    nowServingTitle: string;
    waitingQueueTitle: string;
    completedTodayTitle: string;
    roomLabel: string;
    intakeReadyBadge: string;
    noTokens: string;
    refreshBtn: string;
    autoRefreshLabel: string;
  };
}

export const translations: Record<Language, Translations> = {
  en: {
    appName: "MediCare",
    appSubtitle: "AI-Powered Clinical History & Medical Document Assistant",
    disclaimerBanner: "EDUCATIONAL PROTOTYPE ONLY — NOT A CLINICAL MEDICAL DEVICE",
    disclaimerDetail: "This system uses synthetic records for academic case-taking demonstration. It does not provide medical diagnoses, prescriptions, or clinical triage.",
    nav: {
      home: "Home",
      kiosk: "Patient Kiosk",
      doctorDashboard: "Doctor Review",
      analytics: "Analytics",
      integrations: "Integration Status",
      settings: "Settings",
      newIntake: "New Patient Check-in"
    },
    consent: {
      title: "Patient Information & Explicit Consent",
      subtitle: "Please read the data protection and prototype demonstration terms carefully.",
      statementTitle: "Informed Kiosk Case-Taking Consent",
      agreeCheckbox: "I have read and voluntarily agree to provide clinical history and sample document records for healthcare review.",
      proceedBtn: "Grant Consent & Begin Intake",
      withdrawBtn: "Withdraw Consent",
      withdrawalNotice: "Withdrawing consent halts intake data processing immediately and restricts summary generation.",
      statusGranted: "Consent Active",
      statusWithdrawn: "Consent Withdrawn"
    },
    registration: {
      title: "Synthetic Patient Check-in",
      subtitle: "Enter basic demographic details to initialize a unique kiosk session.",
      fullName: "Full Name (Synthetic)",
      fullNamePlaceholder: "e.g., Rajesh Sharma",
      age: "Age (Years)",
      agePlaceholder: "e.g., 45",
      gender: "Gender",
      genderMale: "Male",
      genderFemale: "Female",
      genderOther: "Other / Prefer not to say",
      phone: "Contact Phone (Synthetic)",
      phonePlaceholder: "e.g., 98765-43210",
      emergencyContact: "Emergency Kin Name",
      emergencyPhone: "Emergency Contact Phone",
      preferredLanguage: "Preferred Intake Language",
      startKioskBtn: "Create Synthetic Session & Proceed"
    },
    interview: {
      step: "Section",
      page: "Page",
      of: "of",
      questions: "Questions",
      nextBtn: "Next",
      nextGroupBtn: "Save & Next Questions",
      reviewBtn: "Review All Answers",
      prevBtn: "Previous",
      finishBtn: "Review & Complete Intake",
      speakQuestion: "Listen to Question (Audio Assistance)",
      voiceInput: "Voice Dictation (Mic)",
      recording: "Listening... Tap to Stop",
      hearing: "Hearing:",
      voiceSupportedNote: "Web Speech API is active. Voice is transcribed locally in browser with manual fallback.",
      manualInputFallback: "Click here to edit or type manually",
      selectOne: "Select one option:",
      selectMultiple: "Select all that apply:",
      typeHere: "Type your response or tap mic to speak...",
      severityLabel: "Severity Scale (1 = Mild discomfort, 10 = Unbearable pain)",
      requiredBadge: "Required",
      reviewAnswersTitle: "Review Your Intake Answers Before Submission",
      confirmSubmitBtn: "Confirm & Submit to Document Upload",
      editAnswer: "Edit"
    },
    documents: {
      title: "Medical Document & Prescription Assistant",
      subtitle: "Upload prior lab reports, prescriptions, or discharge summaries for browser OCR extraction.",
      dropzoneTitle: "Drop prescription, lab report, or investigation here",
      dropzoneHint: "Supports PDF, PNG, JPG files up to 10MB. OCR runs safely in your browser via Tesseract.js.",
      docTypeLabel: "Document Classification Type",
      docTypes: {
        prescription: "Doctor Prescription (Rx)",
        lab_report: "Diagnostic / Blood Lab Report",
        discharge_summary: "Hospital Discharge Summary",
        investigation_report: "Radiology / Investigation Report",
        other: "Other Medical Document"
      },
      uploadBtn: "Upload & Run OCR",
      runningOcr: "Analyzing document text with client-side OCR...",
      ocrConfidence: "OCR Extraction Confidence",
      ocrCompleted: "Extraction Complete — Please verify accuracy below",
      editOcrTitle: "Extracted Clinical Findings (Editable)",
      editOcrHint: "Handwritten prescriptions may contain errors. Please review and correct extracted text before doctor submission.",
      saveEditBtn: "Save Corrections",
      skipBtn: "Skip Document Upload",
      proceedToSummaryBtn: "Generate Clinical Summary Draft"
    },
    summary: {
      title: "Clinical History Summary Draft",
      subtitle: "Structured intake ready for attending physician verification and amendment.",
      sourceAi: "AI-Organized via Gemini GenAI",
      sourceFallback: "Deterministic Fallback Engine (No API key / offline)",
      statusDraft: "DRAFT — PENDING DOCTOR REVIEW",
      statusReviewed: "REVIEWED & VERIFIED BY PHYSICIAN",
      statusAmended: "AMENDED WITH CLINICAL CORRECTIONS",
      provenanceLabel: "Source Provenance",
      verifiedByDoctor: "Verified By",
      doctorNotes: "Physician Clinical Notes & Observations",
      revisionsHistory: "Summary Revision & Audit History",
      markReviewedBtn: "Confirm Physician Review",
      printSummaryBtn: "Print / Export Summary (PDF)",
      warningFlagsTitle: "Red Flag Emergency Indicators",
      verificationItemsTitle: "Items Requiring Clinician Verification",
      unansweredTitle: "Unanswered or Missing Clinical Fields"
    },
    emergency: {
      alertTitle: "EMERGENCY SYMPTOMS DETECTED",
      alertSubtitle: "Immediate in-person emergency medical assessment required!",
      triageInstruction: "This kiosk is NOT an emergency triage or ambulance service. The reported symptoms (e.g. chest pain, breathing difficulty, or stroke warning signs) require urgent attention.",
      callEmergency: "Call National Emergency Helpline: 112 / 108",
      dismissForDemo: "Acknowledge Warning (Demo Continuation)"
    },
    doctor: {
      title: "Doctor & Reviewer Clinical Dashboard",
      subtitle: "Review patient intakes, verify extracted documents, and sign off on structured summaries.",
      searchPlaceholder: "Search by Synthetic Ref (e.g. SYN-P-1001) or Name...",
      filterAll: "All Encounters",
      filterCompleted: "Completed",
      filterInProgress: "In Progress",
      filterWarning: "Red Flag Warnings Only",
      filterLanguage: "All Languages",
      patientRef: "Patient Ref",
      patientName: "Patient Name",
      status: "Status",
      language: "Language",
      duration: "Intake Time",
      redFlag: "Warning Flag",
      actions: "Actions",
      viewDetails: "Review Clinical Intake"
    },
    common: {
      loading: "Loading clinical data...",
      error: "An error occurred while loading data.",
      retry: "Retry Action",
      save: "Save",
      cancel: "Cancel",
      confirm: "Confirm",
      syntheticNotice: "All records shown are synthetic and for demonstration only."
    },
    patientPortal: {
      portalTitle: "Patient Portal",
      appointmentsCountLabel: "Appointment(s) on Record",
      bookTitle: "Book an OPD Consultation",
      bookSubtitle: "Select an approved hospital physician, pick a 15-minute slot, and choose Online or Kiosk intake.",
      searchDoctorPlaceholder: "Search doctor name or degree...",
      allDepartments: "All Clinical Departments",
      consultationDate: "Consultation Date",
      availableSlots: "Available 15-Min Slots",
      noSlotsDate: "No OPD consultation windows configured for this date. Please try another day.",
      reasonLabel: "Reason for Visit (Optional)",
      reasonPlaceholder: "Briefly describe your visit reason or main symptom...",
      intakeChoiceLabel: "Where would you like to complete your clinical intake interview?",
      optOnlineTitle: "Online Right Now",
      optOnlineDesc: "Fill symptoms from your phone or PC.",
      optKioskTitle: "Hospital Digital Machine",
      optKioskDesc: "Generate a one-time MK code + QR for lobby kiosk.",
      confirmBookBtn: "Confirm OPD Appointment",
      scheduledVisitsTitle: "My Scheduled Visits",
      scheduledVisitsSubtitle: "Track OPD tokens, open Online or Digital Machine intake, and view issued prescriptions.",
      noBookingsYet: "No appointments booked yet. Choose a doctor and slot on the left to book your visit.",
      startOnlineBtn: "Start Online Intake",
      resumeOnlineBtn: "Resume Online Intake",
      takeOnKioskBtn: "Take on Digital Machine",
      reissueKioskBtn: "Re-issue Kiosk Code",
      viewSummaryBtn: "View Summary",
      prescriptionBtn: "Prescription",
      cancelVisitBtn: "Cancel",
      issuedRxTitle: "Issued Digital Prescriptions",
      noIssuedRx: "Your locked digital prescriptions appear here automatically after doctor consultation.",
      kioskPassHeader: "Hospital Digital Machine Pass (Single-Use)",
      openKioskNowBtn: "Open Digital Machine Now",
      printPassBtn: "Print Pass",
      singleUseCodeLabel: "Single-Use Check-In Code"
    },
    reception: {
      title: "OPD Reception Desk",
      subtitle: "Walk-In Registration, Slot Assignment & Single-Use Kiosk Token Printing",
      refreshQueue: "Refresh Queue",
      findRegisterTitle: "1. Find or Register Patient",
      newWalkInBtn: "New Walk-In Patient",
      backToSearchBtn: "Back to Search",
      registerWalkInBtn: "Register Walk-In & Select Patient",
      scheduleTitle: "2. Schedule Slot & Issue Kiosk Code",
      scheduleSubtitle: "Assign a doctor consultation slot and issue a single-use kiosk slip + QR code.",
      doctorLabel: "Doctor",
      visitDateLabel: "Visit Date",
      availableSlotsLabel: "Available Time Slots",
      noSlotsLabel: "No OPD windows available on this date.",
      reasonLabel: "Visit Reason / Triage Note (Optional)",
      generateSlipCheck: "Generate single-use Hospital Digital Machine check-in code (MK-XXXX-XXXX) immediately",
      confirmBookSlipBtn: "Confirm Booking & Generate Slip",
      queueTitle: "OPD Reception Queue",
      queueSubtitle: "Monitor online and walk-in bookings, record triage vitals, issue kiosk codes, or print issued prescriptions.",
      colTokenRef: "Token / Ref",
      colPatient: "Patient",
      colDoctorRoom: "Doctor & Room",
      colSchedule: "Schedule",
      colStatusIntake: "Status & Intake",
      colKioskCode: "Kiosk Code",
      colActions: "Actions",
      slipHeader: "MediCare OPD — Hospital Digital Machine Slip (Synthetic Demo)",
      printSlipBtn: "Print Kiosk Slip",
      singleUseCodeTitle: "Single-Use Kiosk Check-In Code",
      slipFooterNote: "Proceed to the Hospital Digital Machine, scan the QR or enter this one-time code to complete your bilingual interview before consultation. Passwords are never printed on slips.",
      printRxBtn: "Print Rx",
      vitalsBtn: "Vitals",
      issueCodeBtn: "Issue Code",
      reissueCodeBtn: "Re-issue Code",
      revokeBtn: "Revoke"
    },
    prescription: {
      hospitalTitle: "MediCare Integrated OPD",
      recordSubtitle: "Digital Prescription & Consultation Record",
      disclaimer: "EDUCATIONAL ACADEMIC PROTOTYPE ONLY — SYNTHETIC PATIENT DATA — NOT VALID FOR REAL CLINICAL DISPENSING",
      issuedLocked: "ISSUED (IMMUTABLE)",
      draftBadge: "DRAFT",
      patientHeading: "Synthetic Patient",
      doctorHeading: "Consulting Physician",
      vitalsHeading: "Recorded OPD Vitals (Triage / Clinician)",
      diagnosisHeading: "Clinical Impression / Diagnosis",
      medsHeading: "Rx — Prescribed Medications",
      colMedicine: "Medicine",
      colDosage: "Dosage",
      colFrequency: "Frequency",
      colDuration: "Duration",
      colInstructions: "Instructions",
      adviceHeading: "Advice & Precautions",
      followUpHeading: "Follow-Up & Issue Stamp",
      backToPortal: "Back to Portal",
      printPageBtn: "Print Page",
      downloadPdfBtn: "Download Official PDF"
    },
    queueBoard: {
      title: "Waiting-Room OPD Token Display",
      subtitle: "Live anonymized consultation queue across hospital rooms",
      privacyBanner: "PRIVACY-SAFE PUBLIC DISPLAY — Shows OPD Token Numbers and Rooms Only (Zero Patient Names or Clinical Details)",
      nowServingTitle: "Now In Consultation",
      waitingQueueTitle: "Upcoming Waiting Queue",
      completedTodayTitle: "Completed Earlier Today",
      roomLabel: "OPD Room",
      intakeReadyBadge: "Intake Summary Ready",
      noTokens: "No active tokens scheduled for this date.",
      refreshBtn: "Refresh Board",
      autoRefreshLabel: "Auto-refresh every 15s"
    }
  },
  hi: {
    appName: "मेडीकेयर (MediCare)",
    appSubtitle: "एआई-संचालित नैदानिक इतिहास एवं चिकित्सा दस्तावेज सहायक",
    disclaimerBanner: "केवल शैक्षणिक प्रोटोटाइप — यह कोई चिकित्सीय उपकरण नहीं है",
    disclaimerDetail: "यह प्रणाली शैक्षणिक प्रदर्शन के लिए सिंथेटिक (काल्पनिक) डेटा का उपयोग करती है। यह चिकित्सीय निदान, दवा पर्चा या आपातकालीन वर्गीकरण प्रदान नहीं करती।",
    nav: {
      home: "मुख्य पृष्ठ",
      kiosk: "मरीज कियोस्क",
      doctorDashboard: "डॉक्टर समीक्षा",
      analytics: "एनालिटिक्स",
      integrations: "एकीकरण स्थिति",
      settings: "सेटिंग्स",
      newIntake: "नया मरीज पंजीकरण"
    },
    consent: {
      title: "मरीज की सहमति एवं सूचना",
      subtitle: "कृपया डेटा सुरक्षा एवं शैक्षणिक नियमों को ध्यानपूर्वक पढ़ें।",
      statementTitle: "संसूचित कियोस्क इतिहास संग्रह सहमति",
      agreeCheckbox: "मैंने नियम पढ़ लिए हैं और डॉक्टर की समीक्षा हेतु अपनी जानकारी और दस्तावेज प्रदान करने की स्वेच्छा से सहमति देता/देती हूँ।",
      proceedBtn: "सहमति दें एवं साक्षात्कार शुरू करें",
      withdrawBtn: "सहमति वापस लें",
      withdrawalNotice: "सहमति वापस लेने पर डेटा प्रसंस्करण तत्काल रोक दिया जाता है।",
      statusGranted: "सहमति सक्रिय",
      statusWithdrawn: "सहमति वापस ली गई"
    },
    registration: {
      title: "सिंथेटिक मरीज पंजीकरण",
      subtitle: "कियोस्क सत्र शुरू करने के लिए सामान्य विवरण दर्ज करें।",
      fullName: "पूरा नाम (सिंथेटिक)",
      fullNamePlaceholder: "उदा. राजेश शर्मा",
      age: "उम्र (वर्ष)",
      agePlaceholder: "उदा. 45",
      gender: "लिंग",
      genderMale: "पुरुष",
      genderFemale: "महिला",
      genderOther: "अन्य / बताना नहीं चाहते",
      phone: "फोन नंबर (सिंथेटिक)",
      phonePlaceholder: "उदा. 98765-43210",
      emergencyContact: "आपातकालीन संपर्क व्यक्ति का नाम",
      emergencyPhone: "आपातकालीन फोन नंबर",
      preferredLanguage: "पसंदीदा भाषा",
      startKioskBtn: "सत्र शुरू करें एवं आगे बढ़ें"
    },
    interview: {
      step: "अनुभाग",
      page: "पृष्ठ",
      of: "का",
      questions: "प्रश्न",
      nextBtn: "अगला",
      nextGroupBtn: "सहेजें एवं अगले प्रश्न",
      reviewBtn: "सभी उत्तरों की समीक्षा करें",
      prevBtn: "पिछला",
      finishBtn: "समीक्षा करें एवं पूर्ण करें",
      speakQuestion: "प्रश्न सुनें (ऑडियो सहायता)",
      voiceInput: "बोलकर दर्ज करें (माइक)",
      recording: "सुन रहे हैं... रोकने के लिए दबाएं",
      hearing: "सुनाई दे रहा है:",
      voiceSupportedNote: "वेब स्पीच एपीआई सक्रिय है। आवाज को ब्राउज़र में ही पहचाना जाता है।",
      manualInputFallback: "हाथ से लिखने या बदलने के लिए यहां क्लिक करें",
      selectOne: "एक विकल्प चुनें:",
      selectMultiple: "लागू होने वाले सभी विकल्प चुनें:",
      typeHere: "अपना उत्तर लिखें या बोलने के लिए माइक दबाएं...",
      severityLabel: "गंभीरता पैमाना (1 = हल्का दर्द, 10 = असहनीय दर्द)",
      requiredBadge: "आवश्यक",
      reviewAnswersTitle: "जमा करने से पहले अपने उत्तरों की समीक्षा करें",
      confirmSubmitBtn: "पुष्टि करें एवं दस्तावेज अपलोड पर जाएं",
      editAnswer: "बदलें"
    },
    documents: {
      title: "चिकित्सा दस्तावेज एवं पर्चा सहायक",
      subtitle: "ब्राउज़र ओसीआर निष्कर्षण के लिए पुरानी जांच रिपोर्ट, पर्चे या डिस्चार्ज समरी अपलोड करें।",
      dropzoneTitle: "दवा का पर्चा, लैब रिपोर्ट या जांच यहां अपलोड करें",
      dropzoneHint: "पीडीएफ (PDF), पीएनजी (PNG), जेपीजी (JPG) 10MB तक समर्थित। ओसीआर ब्राउज़र में सुरक्षित रूप से चलता है।",
      docTypeLabel: "दस्तावेज का प्रकार",
      docTypes: {
        prescription: "डॉक्टर का पर्चा (Rx)",
        lab_report: "खून / डायग्नोस्टिक लैब रिपोर्ट",
        discharge_summary: "अस्पताल डिस्चार्ज सारांश",
        investigation_report: "एक्स-रे / सोनोग्राफी रिपोर्ट",
        other: "अन्य चिकित्सा दस्तावेज"
      },
      uploadBtn: "अपलोड करें एवं ओसीआर चलाएं",
      runningOcr: "दस्तावेज के पाठ का विश्लेषण किया जा रहा है...",
      ocrConfidence: "ओसीआर सटीकता विश्वास",
      ocrCompleted: "निष्कर्षण पूर्ण — कृपया नीचे सटीकता की पुष्टि करें",
      editOcrTitle: "निकाला गया नैदानिक विवरण (संपादन योग्य)",
      editOcrHint: "हस्तलिखित पर्चों में त्रुटियां हो सकती हैं। डॉक्टर को भेजने से पहले कृपया पाठ की जांच करें।",
      saveEditBtn: "संशोधन सहेजें",
      skipBtn: "दस्तावेज छोड़ें (आगे बढ़ें)",
      proceedToSummaryBtn: "नैदानिक सारांश तैयार करें"
    },
    summary: {
      title: "नैदानिक इतिहास सारांश प्रारूप",
      subtitle: "उपस्थित चिकित्सक द्वारा सत्यापन एवं संशोधन हेतु संरचित सारांश।",
      sourceAi: "जेमिनी एआई (Gemini AI) द्वारा व्यवस्थित",
      sourceFallback: "नियतात्मक बैकअप इंजन (ऑफ़लाइन / बिना एपीआई कुंजी)",
      statusDraft: "प्रारूप — डॉक्टर समीक्षा प्रतीक्षित",
      statusReviewed: "चिकित्सक द्वारा सत्यापित एवं स्वीकृत",
      statusAmended: "चिकित्सीय टिप्पणियों सहित संशोधित",
      provenanceLabel: "स्रोत उत्पत्ति",
      verifiedByDoctor: "सत्यापनकर्ता",
      doctorNotes: "चिकित्सक नैदानिक टिप्पणियां",
      revisionsHistory: "संशोधन एवं ऑडिट इतिहास",
      markReviewedBtn: "समीक्षा स्वीकृत करें",
      printSummaryBtn: "प्रिंट / पीडीएफ निर्यात करें",
      warningFlagsTitle: "आपातकालीन चेतावनी संकेत (Red Flags)",
      verificationItemsTitle: "चिकित्सक द्वारा सत्यापित की जाने वाली बातें",
      unansweredTitle: "अनुत्तरित या छूटे हुए विवरण"
    },
    emergency: {
      alertTitle: "आपातकालीन लक्षण पाए गए",
      alertSubtitle: "तत्काल आपातकालीन चिकित्सा सहायता आवश्यक है!",
      triageInstruction: "यह कियोस्क आपातकालीन सेवा नहीं है। आपके द्वारा बताए गए लक्षण (जैसे सीने में तेज दर्द, सांस लेने में अत्यधिक तकलीफ या पक्षाघात के लक्षण) तत्काल आपातकालीन देखभाल की मांग करते हैं।",
      callEmergency: "राष्ट्रीय आपातकालीन नंबर डायल करें: 112 / 108",
      dismissForDemo: "चेतावनी समझी (डेमो जारी रखें)"
    },
    doctor: {
      title: "डॉक्टर एवं समीक्षक डैशबोर्ड",
      subtitle: "मरीजों के इतिहास की समीक्षा करें, ओसीआर दस्तावेजों को जांचें और सारांश स्वीकृत करें।",
      searchPlaceholder: "सिंथेटिक संदर्भ (SYN-P-1001) या नाम से खोजें...",
      filterAll: "सभी सत्र",
      filterCompleted: "पूर्ण साक्षात्कार",
      filterInProgress: "प्रगति में",
      filterWarning: "केवल चेतावनी वाले मरीज",
      filterLanguage: "सभी भाषाएँ",
      patientRef: "मरीज संदर्भ",
      patientName: "मरीज का नाम",
      status: "स्थिति",
      language: "भाषा",
      duration: "समय",
      redFlag: "चेतावनी",
      actions: "कार्रवाई",
      viewDetails: "नैदानिक इतिहास देखें"
    },
    common: {
      loading: "डेटा लोड हो रहा है...",
      error: "डेटा लोड करते समय त्रुटि हुई।",
      retry: "पुनः प्रयास करें",
      save: "सहेजें",
      cancel: "रद्द करें",
      confirm: "पुष्टि करें",
      syntheticNotice: "प्रदर्शित सभी रिकॉर्ड सिंथेटिक (काल्पनिक) हैं।"
    },
    patientPortal: {
      portalTitle: "मरीज़ पोर्टल",
      appointmentsCountLabel: "पंजीकृत अपॉइंटमेंट",
      bookTitle: "ओपीडी परामर्श बुक करें",
      bookSubtitle: "स्वीकृत डॉक्टर चुनें, 15-मिनट का समय स्लॉट चुनें और ऑनलाइन या कियोस्क माध्यम तय करें।",
      searchDoctorPlaceholder: "डॉक्टर का नाम या डिग्री खोजें...",
      allDepartments: "सभी चिकित्सा विभाग",
      consultationDate: "परामर्श की तिथि",
      availableSlots: "उपलब्ध 15-मिनट के स्लॉट",
      noSlotsDate: "इस तिथि के लिए कोई स्लॉट उपलब्ध नहीं है। कृपया दूसरी तिथि चुनें।",
      reasonLabel: "परामर्श का कारण (वैकल्पिक)",
      reasonPlaceholder: "अपनी समस्या या मुख्य लक्षण संक्षेप में लिखें...",
      intakeChoiceLabel: "आप अपना लक्षण साक्षात्कार (इंटरव्यू) कहाँ देना चाहते हैं?",
      optOnlineTitle: "अभी ऑनलाइन भरें",
      optOnlineDesc: "अपने फ़ोन या कंप्यूटर से लक्षण दर्ज करें।",
      optKioskTitle: "अस्पताल डिजिटल मशीन",
      optKioskDesc: "लॉबी कियोस्क के लिए एकल-उपयोग MK कोड व QR प्राप्त करें।",
      confirmBookBtn: "ओपीडी अपॉइंटमेंट पक्का करें",
      scheduledVisitsTitle: "मेरे निर्धारित अपॉइंटमेंट",
      scheduledVisitsSubtitle: "अपने टोकन देखें, ऑनलाइन या कियोस्क इंटरव्यू शुरू करें, और जारी पर्चा देखें।",
      noBookingsYet: "अभी कोई अपॉइंटमेंट बुक नहीं है। शुरू करने के लिए बाईं ओर से डॉक्टर और स्लॉट चुनें।",
      startOnlineBtn: "ऑनलाइन इंटरव्यू शुरू करें",
      resumeOnlineBtn: "ऑनलाइन इंटरव्यू जारी रखें",
      takeOnKioskBtn: "डिजिटल मशीन पर दें",
      reissueKioskBtn: "नया कियोस्क कोड लें",
      viewSummaryBtn: "सारांश देखें",
      prescriptionBtn: "दवा पर्चा",
      cancelVisitBtn: "रद्द करें",
      issuedRxTitle: "जारी किए गए डिजिटल पर्चे (Rx)",
      noIssuedRx: "डॉक्टर से परामर्श पूर्ण होने के बाद आपके लॉक किए गए पर्चे यहाँ दिखाई देंगे।",
      kioskPassHeader: "अस्पताल डिजिटल मशीन पास (केवल एक बार उपयोग)",
      openKioskNowBtn: "अभी डिजिटल मशीन खोलें",
      printPassBtn: "पास प्रिंट करें",
      singleUseCodeLabel: "एकल-उपयोग चेक-इन कोड"
    },
    reception: {
      title: "ओपीडी रिसेप्शन डेस्क",
      subtitle: "वॉक-इन पंजीकरण, स्लॉट बुकिंग एवं कियोस्क टोकन पर्ची जारी करना",
      refreshQueue: "कतार रिफ्रेश करें",
      findRegisterTitle: "1. मरीज़ खोजें या पंजीकृत करें",
      newWalkInBtn: "नया वॉक-इन मरीज़",
      backToSearchBtn: "खोज पर वापस जाएं",
      registerWalkInBtn: "वॉक-इन पंजीकृत करें व चुनें",
      scheduleTitle: "2. स्लॉट बुक करें व कियोस्क कोड दें",
      scheduleSubtitle: "डॉक्टर का परामर्श समय चुनें और सिंगल-यूज़ कियोस्क पर्ची व QR कोड जारी करें।",
      doctorLabel: "डॉक्टर",
      visitDateLabel: "विज़िट की तिथि",
      availableSlotsLabel: "उपलब्ध समय स्लॉट",
      noSlotsLabel: "इस तिथि के लिए कोई ओपीडी स्लॉट उपलब्ध नहीं है।",
      reasonLabel: "परामर्श का कारण / ट्रायज नोट (वैकल्पिक)",
      generateSlipCheck: "अस्पताल डिजिटल मशीन का सिंगल-यूज़ कोड (MK-XXXX-XXXX) तुरंत बनाएं",
      confirmBookSlipBtn: "बुकिंग पक्की करें व पर्ची बनाएं",
      queueTitle: "ओपीडी रिसेप्शन कतार",
      queueSubtitle: "ऑनलाइन व वॉक-इन बुकिंग देखें, वाइटल्स दर्ज करें, कियोस्क कोड दें या जारी पर्चा प्रिंट करें।",
      colTokenRef: "टोकन / संदर्भ",
      colPatient: "मरीज़",
      colDoctorRoom: "डॉक्टर व कक्ष",
      colSchedule: "समय",
      colStatusIntake: "स्थिति व इंटरव्यू",
      colKioskCode: "कियोस्क कोड",
      colActions: "कार्रवाई",
      slipHeader: "मेडीकेयर ओपीडी — अस्पताल डिजिटल मशीन पर्ची (सिंथेटिक डेमो)",
      printSlipBtn: "कियोस्क पर्ची प्रिंट करें",
      singleUseCodeTitle: "एकल-उपयोग कियोस्क चेक-इन कोड",
      slipFooterNote: "परामर्श से पहले अपना द्विभाषी लक्षण साक्षात्कार पूरा करने के लिए डिजिटल मशीन पर QR स्कैन करें या यह कोड दर्ज करें। पासवर्ड कभी पर्ची पर प्रिंट नहीं होते।",
      printRxBtn: "पर्चा प्रिंट",
      vitalsBtn: "वाइटल्स",
      issueCodeBtn: "कोड जारी करें",
      reissueCodeBtn: "पुनः कोड जारी करें",
      revokeBtn: "निरस्त करें"
    },
    prescription: {
      hospitalTitle: "मेडीकेयर एकीकृत ओपीडी",
      recordSubtitle: "डिजिटल पर्चा एवं परामर्श रिकॉर्ड",
      disclaimer: "केवल शैक्षणिक प्रोटोटाइप — सिंथेटिक मरीज़ डेटा — वास्तविक चिकित्सा वितरण हेतु मान्य नहीं",
      issuedLocked: "जारी व लॉक किया गया",
      draftBadge: "प्रारूप (ड्राफ्ट)",
      patientHeading: "सिंथेटिक मरीज़",
      doctorHeading: "परामर्श चिकित्सक",
      vitalsHeading: "दर्ज ओपीडी वाइटल्स (ट्रायज / चिकित्सक)",
      diagnosisHeading: "नैदानिक निष्कर्ष / निदान",
      medsHeading: "Rx — निर्धारित दवाइयाँ",
      colMedicine: "दवा का नाम",
      colDosage: "खुराक",
      colFrequency: "कब लें",
      colDuration: "अवधि",
      colInstructions: "निर्देश",
      adviceHeading: "चिकित्सीय सलाह एवं सावधानियाँ",
      followUpHeading: "फ़ॉलो-अप तिथि एवं मुहर",
      backToPortal: "पोर्टल पर वापस जाएं",
      printPageBtn: "पृष्ठ प्रिंट करें",
      downloadPdfBtn: "आधिकारिक PDF डाउनलोड करें"
    },
    queueBoard: {
      title: "प्रतीक्षालय ओपीडी टोकन डिस्प्ले बोर्ड",
      subtitle: "अस्पताल कक्षों की लाइव गुमनाम परामर्श कतार",
      privacyBanner: "गोपनीयता-सुरक्षित सार्वजनिक डिस्प्ले — केवल टोकन नंबर और कक्ष दिखाए जाते हैं (मरीज़ का नाम या बीमारी नहीं)",
      nowServingTitle: "अभी परामर्श में",
      waitingQueueTitle: "प्रतीक्षा कतार (अगले टोकन)",
      completedTodayTitle: "आज पूर्ण हुए परामर्श",
      roomLabel: "ओपीडी कक्ष",
      intakeReadyBadge: "इंटरव्यू सारांश तैयार",
      noTokens: "इस तिथि के लिए कोई सक्रिय टोकन निर्धारित नहीं है।",
      refreshBtn: "बोर्ड रिफ्रेश करें",
      autoRefreshLabel: "हर 15 सेकंड में ऑटो-अपडेट"
    }
  }
};

