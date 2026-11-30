export type LanguageCode = "en" | "hi";

export type StaffRole = "receptionist" | "triage_nurse" | "doctor" | "admin";

export type AnswerState =
  | "reported_present"
  | "reported_absent"
  | "not_asked"
  | "not_provided"
  | "unable_to_answer";

export interface ApiEnvelope<T> {
  success: boolean;
  message: string;
  data: T;
  meta: {
    timestamp: string;
    academic_prototype: boolean;
  };
}

export interface AuthUser {
  id: number;
  username: string;
  email: string;
  full_name: string;
  role: StaffRole;
  is_active: boolean;
  last_login_at: string | null;
  doctor_profile: {
    id: number;
    department_id: number;
    registration_number: string | null;
    qualification: string;
    consultation_room: string | null;
    slot_duration_minutes: number;
    is_available: boolean;
  } | null;
}

export interface LoginResponseData {
  access_token: string;
  token_type: "bearer";
  csrf_token: string;
  expires_in_seconds: number;
  user: AuthUser;
}

export interface Department {
  id: number;
  code: string;
  name: string;
  name_hi: string;
  description: string | null;
  room_number: string | null;
  is_active: boolean;
}

export interface DoctorSummary {
  id: number;
  department_id: number;
  full_name: string;
  qualification: string;
  consultation_room: string | null;
  slot_duration_minutes: number;
  is_available: boolean;
}

export interface Patient {
  id: number;
  uhid: string;
  full_name: string;
  date_of_birth: string | null;
  age_years: number | null;
  sex: "male" | "female" | "other" | "unspecified";
  phone: string | null;
  address: string | null;
  preferred_language: LanguageCode;
  emergency_contact_name: string | null;
  emergency_contact_phone: string | null;
  is_synthetic: boolean;
  created_at: string;
}

export interface DuplicateCandidate {
  patient: Patient;
  match_level: "exact_uhid" | "strong_match" | "possible_match";
  matched_fields: string[];
  requires_manual_review: boolean;
}

export interface DuplicateCheckResult {
  has_exact_uhid: boolean;
  has_strong_matches: boolean;
  has_possible_matches: boolean;
  candidates: DuplicateCandidate[];
  guidance: string;
}

export interface Encounter {
  id: number;
  encounter_code: string;
  patient_id: number;
  patient_uhid: string | null;
  patient_name: string | null;
  department_id: number;
  department_code: string | null;
  department_name: string | null;
  department_name_hi: string | null;
  room_number: string | null;
  doctor_id: number | null;
  doctor_name: string | null;
  appointment_id: number | null;
  encounter_type: string;
  service_date: string;
  token_number: number;
  token_display: string;
  status: string;
  selected_language: LanguageCode;
  is_escalated: boolean;
  created_at: string;
}

export interface VisitCodeDetails {
  visit_code_id: number;
  encounter_id: number;
  visit_code: string;
  qr_token: string;
  expires_at: string;
  token_display: string;
  note: string;
}

export interface WalkInOrCheckInOut {
  encounter: Encounter;
  visit_code_details: VisitCodeDetails | null;
}

export interface TokenSlip {
  hospital_name: string;
  academic_disclaimer: string;
  encounter_id: number;
  encounter_code: string;
  token_display: string;
  service_date: string;
  department_name: string;
  department_name_hi: string;
  room_number: string | null;
  doctor_name: string | null;
  patient_uhid: string;
  patient_name: string;
  has_active_visit_code: boolean;
  visit_code_expires_at: string | null;
  instructions_en: string;
  instructions_hi: string;
}

export interface KioskRedeemResponse {
  patient_token: string;
  token_type: "bearer";
  encounter_id: number;
  encounter_code: string;
  token_display: string;
  department_code: string;
  department_name: string;
  department_name_hi: string;
  selected_language: LanguageCode;
  kiosk_inactivity_timeout_seconds: number;
  kiosk_warning_seconds: number;
}

export interface TemplateChip {
  value: string;
  en: string;
  hi: string;
}

export interface TemplateQuestion {
  key: string;
  section: "present_illness" | "medical_history" | "department_specific" | "review_of_systems";
  type?: "text" | "single_choice" | "text_with_chips" | "multi_choice_with_text";
  required?: boolean;
  label_en: string;
  label_hi: string;
  options?: TemplateChip[];
  chips?: TemplateChip[];
  system?: string;
  conditional_on?: {
    question_key: string;
    includes?: string;
    includes_any?: string[];
  };
}

export interface TemplateSchema {
  department_code: string;
  version: number;
  common_questions: TemplateQuestion[];
  department_questions: TemplateQuestion[];
  review_of_systems: TemplateQuestion[];
}

export interface ConsentRecord {
  id: number;
  encounter_id: number;
  consent_type: string;
  consent_version: string;
  language: LanguageCode;
  accepted: boolean;
  accepted_at: string | null;
  withdrawn_at: string | null;
}

export interface InterviewAnswerRecord {
  id?: number;
  section: "present_illness" | "medical_history" | "review_of_systems" | "department_specific";
  question_key: string;
  question_label_snapshot: string;
  answer_state: AnswerState;
  answer_value_json: { selected?: string[]; choice?: string; text?: string } | null;
  original_text: string | null;
  language: LanguageCode;
  answered_at?: string;
}

export interface EmergencyWarning {
  id: number;
  rule_id: string;
  rule_version: string;
  severity: string;
  title: string;
  title_hi: string | null;
  is_demo_rule: boolean;
  resolution_state: string;
  triggered_at: string;
}

export interface EmergencyNotice {
  has_active_warning: boolean;
  disclaimer_en: string;
  disclaimer_hi: string;
  warnings: EmergencyWarning[];
}

export interface PatientIntakeWorkspace {
  encounter_id: number;
  encounter_code: string;
  token_display: string;
  status: string;
  selected_language: LanguageCode;
  department_code: string;
  department_name: string;
  department_name_hi: string;
  template_version_id: number | null;
  template_schema: TemplateSchema | null;
  consent: ConsentRecord | null;
  answers: InterviewAnswerRecord[];
  emergency_notice: EmergencyNotice;
  editable_by_patient: boolean;
  intake_started_at: string | null;
  intake_completed_at: string | null;
}

export interface PatientEncounterStatus {
  encounter_id: number;
  encounter_code: string;
  token_display: string;
  status: string;
  department_name: string;
  department_name_hi: string;
  room_number: string | null;
  selected_language: LanguageCode;
  consent_accepted: boolean;
  answered_count: number;
  intake_completed_at: string | null;
  has_emergency_warning: boolean;
  emergency_disclaimer_en: string | null;
  emergency_disclaimer_hi: string | null;
  last_updated_at: string;
}

export interface VitalSignRecord {
  id: number;
  encounter_id: number;
  systolic_bp: number | null;
  diastolic_bp: number | null;
  pulse_bpm: number | null;
  respiratory_rate: number | null;
  temperature_c: number | null;
  spo2_percent: number | null;
  height_cm: number | null;
  weight_kg: number | null;
  additional_measurements_json: Record<string, unknown> | null;
  nurse_observations: string | null;
  source: string;
  measured_at: string;
  recorded_by_user_id: number;
  recorded_by_name: string | null;
  created_at: string;
}

export interface RedFlagEventRecord {
  id: number;
  encounter_id: number;
  rule_id: string;
  rule_version: string;
  rule_category: string;
  severity: string;
  title: string;
  title_hi: string | null;
  matched_input_json: Record<string, unknown>;
  is_demo_rule: boolean;
  resolution_state: string;
  acknowledged_by_user_id: number | null;
  acknowledged_by_name: string | null;
  acknowledged_at: string | null;
  override_reason: string | null;
  triggered_at: string;
}

export interface TriageQueueItem {
  encounter_id: number;
  encounter_code: string;
  token_display: string;
  patient_id: number;
  patient_uhid: string;
  patient_name: string;
  department_id: number;
  department_name: string;
  department_name_hi: string;
  status: string;
  is_escalated: boolean;
  active_warning_count: number;
  vitals_count: number;
  selected_language: LanguageCode;
  created_at: string;
}

export interface TriageEncounterDetail {
  encounter_id: number;
  encounter_code: string;
  token_display: string;
  status: string;
  is_escalated: boolean;
  escalated_at: string | null;
  patient_id: number;
  patient_uhid: string;
  patient_name: string;
  age_years: number | null;
  sex: string;
  department_name: string;
  department_name_hi: string;
  selected_language: LanguageCode;
  intake_answers: InterviewAnswerRecord[];
  vitals: VitalSignRecord[];
  red_flag_events: RedFlagEventRecord[];
  vital_warning_rules: {
    rule_version?: string;
    disclaimer?: string;
    rules?: Array<{
      rule_id: string;
      metric: string;
      operator: string;
      threshold: number;
      unit: string;
      title: string;
    }>;
  };
  safety_disclaimer: string;
}

export interface VitalRecordResult {
  vital: VitalSignRecord;
  triggered_warnings: RedFlagEventRecord[];
  encounter_status: string;
  safety_note: string;
}

export type DocumentCategory =
  | "prescription"
  | "lab_report"
  | "discharge_summary"
  | "investigation_report"
  | "imaging_report"
  | "other";

export type ExtractionStatus = "pending" | "processing" | "completed" | "failed" | "manual_only";

export interface DocumentExtraction {
  id: number;
  document_id: number;
  raw_ocr_text: string | null;
  corrected_text: string | null;
  ocr_engine: string;
  ocr_language: string;
  average_confidence: number | null;
  is_manually_corrected: boolean;
  corrected_by_user_id: number | null;
  corrected_at: string | null;
  updated_at: string;
}

export interface MedicalDocument {
  id: number;
  encounter_id: number;
  patient_id: number;
  document_category: DocumentCategory;
  original_filename: string;
  mime_type: string;
  file_size_bytes: number;
  page_count: number | null;
  sha256_checksum: string;
  extraction_status: ExtractionStatus;
  uploaded_via: string;
  created_at: string;
  extraction: DocumentExtraction | null;
  provenance_label: string;
}

export interface EncounterAIDraft {
  id: number;
  encounter_id: number;
  version: number;
  draft_content_json: {
    patient_reference: string;
    encounter_reference: string;
    chief_complaint: { text: string | null; provenance: string };
    history_of_present_illness: { text: string | null; provenance: string };
    relevant_medical_history: { text: string | null; provenance: string };
    surgical_history: { text: string | null; provenance: string };
    current_medications_reported: { items: string[]; raw_text: string | null; provenance: string };
    allergies_reported: {
      items: Array<{ allergen_name: string; reaction: string | null; severity: string; provenance: string }>;
      raw_intake_text?: string | null;
      provenance: string;
    };
    family_and_personal_history: { text: string | null; provenance: string };
    review_of_systems: Array<{ question_key: string; label: string; answer_state: string; details: string | null }>;
    vitals: Record<string, unknown>;
    investigations_and_document_findings: Array<{
      document_id: number;
      category: string;
      filename: string;
      extraction_status: string;
      excerpt: string | null;
      provenance: string;
    }>;
    unanswered_fields: string[];
    conflicting_information: string[];
    items_requiring_doctor_verification: string[];
    emergency_warning_flags: Array<{ rule_id: string; title: string; resolution_state: string; source: string }>;
    generation_timestamp: string;
    summary_status: string;
    generation_mode: "gemini_ai" | "deterministic_demo";
    generation_label: string;
    source_provenance: Record<string, string>;
  };
  generation_mode: string;
  model_id: string;
  prompt_version: string;
  schema_version: string;
  processing_status: string;
  error_message: string | null;
  processing_timestamp: string;
  review_status: string;
  reviewer_user_id: number | null;
  review_timestamp: string | null;
}

export interface ClinicalNote {
  id: number;
  encounter_id: number;
  author_user_id: number;
  source_ai_draft_id: number | null;
  version_number: number;
  chief_complaint: string | null;
  history_of_present_illness: string | null;
  past_medical_history: string | null;
  examination_notes: string | null;
  clinical_impression: string | null;
  advice_and_plan: string | null;
  follow_up_date: string | null;
  status: string;
  is_signed: boolean;
  signed_at: string | null;
  signed_by_user_id: number | null;
  amendment_reason: string | null;
  parent_note_id: number | null;
  created_at: string;
  updated_at: string;
}

export interface MedicationItem {
  medicine_name: string;
  dosage: string;
  frequency: string;
  duration: string;
  instructions?: string;
}

export interface AllergyWarningItem {
  medicine_name: string;
  mapped_ingredient: string | null;
  allergen_group: string | null;
  matched_allergy_id: number | null;
  matched_allergen_name: string | null;
  matched_reaction: string | null;
  warning_type: "conflict_detected" | "mapping_unavailable";
  message: string;
}

export interface AllergyCheckResult {
  allergy_check_status: "no_known_conflict_in_catalog" | "potential_conflict_detected" | "mapping_unavailable";
  requires_doctor_review: boolean;
  warnings: AllergyWarningItem[];
  disclaimer: string;
}

export interface PrescriptionRecord {
  id: number;
  prescription_number: string;
  encounter_id: number;
  doctor_id: number;
  clinical_impression: string | null;
  follow_up_date: string | null;
  general_advice: string | null;
  medications_json: MedicationItem[];
  allergy_check_status: string;
  allergy_warnings_json: AllergyWarningItem[] | null;
  allergy_override_reason: string | null;
  status: string;
  signed_at: string | null;
  created_at: string;
}

export interface VitalComparisonMetric {
  metric: string;
  label: string;
  unit: string;
  previous_value: string | null;
  current_value: string | null;
  numeric_difference: number | null;
  previous_measured_at: string | null;
  current_measured_at: string | null;
  previous_source: string | null;
  current_source: string | null;
}

export interface FollowUpComparison {
  has_previous_encounter: boolean;
  previous_encounter_code: string | null;
  previous_encounter_date: string | null;
  current_encounter_code: string;
  current_encounter_date: string;
  comparisons: VitalComparisonMetric[];
  doctor_interpretation_note: string;
}

export interface DoctorQueueItem {
  encounter_id: number;
  encounter_code: string;
  token_display: string;
  patient_id: number;
  patient_uhid: string;
  patient_name: string;
  department_id: number;
  department_name: string;
  department_name_hi: string;
  doctor_id: number | null;
  status: string;
  is_escalated: boolean;
  active_warning_count: number;
  selected_language: LanguageCode;
  created_at: string;
}

export interface DoctorEncounterDetail {
  encounter_id: number;
  encounter_code: string;
  token_display: string;
  service_date: string;
  status: string;
  is_escalated: boolean;
  department_id: number;
  department_name: string;
  department_name_hi: string;
  selected_language: LanguageCode;
  patient: {
    id: number;
    uhid: string;
    full_name: string;
    date_of_birth: string | null;
    age_years: number | null;
    sex: string;
    preferred_language: LanguageCode;
    is_synthetic: boolean;
  };
  allergies: Array<{
    id: number;
    allergen_name: string;
    reaction: string | null;
    severity: string;
    source: string;
    is_active: boolean;
  }>;
  intake_answers: InterviewAnswerRecord[];
  vitals: VitalSignRecord[];
  red_flag_events: RedFlagEventRecord[];
  documents: MedicalDocument[];
  ai_drafts: EncounterAIDraft[];
  clinical_notes: ClinicalNote[];
  prescriptions: PrescriptionRecord[];
  previous_encounters: Array<{
    encounter_id: number;
    encounter_code: string;
    service_date: string;
    department_name: string;
    status: string;
    token_display: string;
  }>;
  follow_up_comparison: FollowUpComparison;
}

export interface AppointmentRecord {
  id: number;
  appointment_code: string;
  patient_id: number;
  patient_uhid: string | null;
  patient_name: string | null;
  department_id: number;
  department_name: string | null;
  doctor_id: number | null;
  doctor_name: string | null;
  start_at: string;
  end_at: string;
  status: string;
  reason: string | null;
  created_at: string;
}

export interface PublicQueueEntry {
  department_code: string;
  department_name: string;
  department_name_hi: string;
  token_display: string;
  doctor_name: string | null;
  room_number: string | null;
  display_status: "Waiting" | "Called";
}

export interface PublicQueueDisplay {
  refresh_seconds: number;
  last_updated_at: string;
  disclaimer: string;
  entries: PublicQueueEntry[];
}

export interface AnalyticsOverview {
  data_notice: string;
  sample_size_encounters: number;
  total_synthetic_patients: number;
  total_encounters: number;
  appointments_count: number;
  walk_in_encounters_count: number;
  completed_interviews_count: number;
  in_progress_interviews_count: number;
  pending_doctor_reviews_count: number;
  uploaded_documents_count: number;
  ocr_status_breakdown: Record<string, number>;
  active_warning_events_count: number;
  department_distribution: Array<{
    department_code: string;
    department_name: string;
    department_name_hi: string;
    count: number;
  }>;
  language_usage: { en: number; hi: number };
  average_interview_completion_minutes: number | null;
  interview_completion_sample_size: number;
  encounters_by_day: Array<{ service_date: string; count: number }>;
  summary_review_status: Record<string, number>;
  summary_generation_mode: Record<string, number>;
}

export interface IntegrationStatusData {
  disclaimer: string;
  items: Array<{
    key: string;
    name: string;
    status: string;
    label: string;
    notes: string;
  }>;
}

export interface KioskDeviceRecord {
  id: number;
  device_code: string;
  name: string;
  location: string;
  department_id: number | null;
  is_active: boolean;
  revoked_at: string | null;
  last_seen_at: string | null;
  created_at: string;
}

export interface AuditEventRecord {
  id: number;
  event_type: string;
  actor_user_id: number | null;
  actor_role: string | null;
  target_type: string | null;
  target_id: string | null;
  encounter_id: number | null;
  ip_address: string | null;
  outcome: string;
  details_json: Record<string, unknown> | null;
  created_at: string;
}

export interface IntakeTemplateRecord {
  id: number;
  department_id: number;
  code: string;
  name: string;
  name_hi: string;
  is_active: boolean;
  latest_version: {
    id: number;
    version_number: number;
    schema_json: Record<string, unknown>;
    is_published: boolean;
    created_at: string;
  } | null;
}
