export type UserRole = 'patient' | 'doctor' | 'reception' | 'superadmin';

export interface Specialty {
  id: number;
  name: string;
  slug: string;
  description?: string;
}

export interface DoctorProfileBrief {
  id: number;
  specialty_id?: number;
  specialty_name?: string;
  qualification: string;
  license_number: string;
  experience_years: number;
  fees: number;
  room_number?: string;
  is_approved: boolean;
}

export interface PatientProfileBrief {
  id: number;
  patient_ref: string;
  age: number;
  gender: string;
  preferred_language: 'en' | 'hi';
  blood_group?: string;
  contact_phone?: string;
}

export interface UserOut {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  must_change_password: boolean;
  created_at: string;
  patient_profile?: PatientProfileBrief | null;
  doctor_profile?: DoctorProfileBrief | null;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: UserOut;
}

export interface AdminMetrics {
  total_patients: number;
  approved_doctors: number;
  pending_doctors: number;
  reception_staff: number;
  total_appointments: number;
  summaries_ready: number;
  prescriptions_issued: number;
}

export interface AdminDoctorRow {
  doctor_profile_id: number;
  user_id: number;
  email: string;
  full_name: string;
  specialty_name?: string;
  qualification: string;
  license_number: string;
  experience_years: number;
  fees: number;
  room_number?: string;
  is_approved: boolean;
  is_active: boolean;
  approved_at?: string;
  created_at: string;
}

export interface AdminUserRow {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  must_change_password: boolean;
  created_at: string;
}

export interface AuditLogRow {
  id: number;
  user_id?: number;
  actor: string;
  event_type: string;
  description: string;
  ip_address?: string;
  timestamp: string;
}

export interface AdminOverview {
  metrics: AdminMetrics;
  pending_doctors: AdminDoctorRow[];
  all_doctors: AdminDoctorRow[];
  receptionists: AdminUserRow[];
  patients: AdminUserRow[];
  recent_audit_logs: AuditLogRow[];
}

export interface Patient {
  id: number;
  patient_ref: string;
  full_name: string;
  age: number;
  gender: string;
  preferred_language: 'en' | 'hi';
  contact_phone?: string;
  emergency_contact_name?: string;
  emergency_contact_phone?: string;
  is_synthetic: boolean;
  created_at: string;
}

export interface Consent {
  id: number;
  patient_id: number;
  encounter_id?: number;
  consent_type: string;
  status: 'granted' | 'withdrawn';
  language: 'en' | 'hi';
  consent_text: string;
  withdrawn_at?: string;
  withdrawal_reason?: string;
  created_at: string;
}

export interface RedFlagAlert {
  rule_id: string;
  severity: 'EMERGENCY' | 'URGENT';
  symptom: string;
  title_en: string;
  title_hi: string;
  message_en: string;
  message_hi: string;
  action_en: string;
  action_hi: string;
  source_question_id: string;
  matched_value: string;
}

export interface Encounter {
  id: number;
  encounter_ref: string;
  patient_id: number;
  appointment_id?: number | null;
  intake_channel?: string;
  language: 'en' | 'hi';
  status: 'in_progress' | 'completed' | 'cancelled';
  has_red_flags: boolean;
  red_flag_details?: string | null;
  started_at: string;
  completed_at?: string;
  duration_seconds?: number;
  created_at: string;
  patient?: Patient;
}

export interface EncounterDetail extends Encounter {
  answers_count: number;
  documents_count: number;
  summary_status?: string | null;
  has_active_consent: boolean;
  appointment_ref?: string | null;
  token_number?: string | null;
  doctor_name?: string | null;
  specialty_name?: string | null;
  room_number?: string | null;
  intake_status?: string | null;
}

export interface InterviewAnswer {
  id?: number;
  encounter_id: number;
  section: string;
  question_id: string;
  question_text_en: string;
  question_text_hi: string;
  answer_value: string;
  input_method: 'touch_choice' | 'text_typed' | 'voice_transcript';
  confidence_score?: number;
  created_at?: string;
}

export interface DocumentExtraction {
  id: number;
  document_id: number;
  raw_extracted_text: string;
  edited_text: string;
  confidence?: number;
  is_manually_edited: boolean;
  edited_by?: string;
  created_at: string;
  updated_at: string;
}

export interface MedicalDocument {
  id: number;
  encounter_id: number;
  patient_id: number;
  original_filename: string;
  file_type: string;
  file_size_bytes: number;
  doc_type: string;
  ocr_status: 'pending' | 'processing' | 'completed' | 'failed' | 'manual_needed';
  upload_timestamp: string;
  extractions: DocumentExtraction[];
}

export interface ClinicalSection {
  title: string;
  content: string;
  provenance: 'Patient-reported' | 'OCR-extracted' | 'AI-organized';
  is_missing: boolean;
  details?: Record<string, any>;
}

export interface MedicationItem {
  name: string;
  dosage?: string;
  frequency?: string;
  provenance: string;
}

export interface AllergyItem {
  allergen: string;
  reaction?: string;
  severity?: string;
  provenance: string;
}

export interface WarningFlagItem {
  rule_id: string;
  symptom: string;
  severity: string;
  source: string;
  description: string;
}

export interface ClinicalSummarySchema {
  patient_ref: string;
  encounter_ref: string;
  generation_timestamp: string;
  summary_status: 'Draft' | 'Reviewed' | 'Amended';
  generation_source: 'gemini_ai' | 'deterministic_demo_fallback';
  educational_disclaimer: string;
  chief_complaint: ClinicalSection;
  history_of_present_illness: ClinicalSection;
  past_medical_history: ClinicalSection;
  past_surgical_history: ClinicalSection;
  current_medications: MedicationItem[];
  medications_provenance: string;
  allergies: AllergyItem[];
  allergies_provenance: string;
  family_history: ClinicalSection;
  personal_and_social_history: ClinicalSection;
  review_of_systems: ClinicalSection;
  investigations_and_documents: ClinicalSection;
  unanswered_or_conflicting_fields: string[];
  items_requiring_clinician_verification: string[];
  emergency_warning_flags: WarningFlagItem[];
}

export interface SummaryRevision {
  id: number;
  revision_number: number;
  previous_status: string;
  new_status: string;
  change_summary: string;
  edited_by: string;
  created_at: string;
}

export interface ClinicalSummary {
  id: number;
  encounter_id: number;
  patient_ref: string;
  encounter_ref: string;
  status: 'draft' | 'reviewed' | 'amended';
  generation_source: 'gemini_ai' | 'deterministic_demo_fallback';
  structured_data: ClinicalSummarySchema;
  clinician_notes?: string;
  reviewed_by?: string;
  reviewed_at?: string;
  created_at: string;
  updated_at: string;
  revisions: SummaryRevision[];
}

export interface TimeSeriesPoint {
  date: string;
  count: number;
}

export interface CategoryCount {
  name: string;
  count: number;
  percentage: number;
}

export interface DashboardMetrics {
  total_patients: number;
  total_encounters: number;
  completed_interviews: number;
  in_progress_interviews: number;
  completion_rate_percentage: number;
  average_completion_time_minutes: number;
  total_documents_uploaded: number;
  encounters_with_warning_flags: number;
  summaries_awaiting_review: number;
  summaries_reviewed: number;
  total_appointments?: number;
  total_prescriptions_issued?: number;
  total_prescriptions_draft?: number;
}

export interface AnalyticsResponse {
  metrics: DashboardMetrics;
  encounters_by_day: TimeSeriesPoint[];
  language_distribution: CategoryCount[];
  document_types_distribution: CategoryCount[];
  summary_status_distribution: CategoryCount[];
  red_flag_symptoms_distribution: CategoryCount[];
  booking_channel_distribution?: CategoryCount[];
  intake_channel_distribution?: CategoryCount[];
  prescription_status_distribution?: CategoryCount[];
  educational_disclaimer: string;
}

export interface IntegrationModuleStatus {
  id: string;
  name: string;
  category: string;
  status: string;
  connected: boolean;
  details: string;
  future_architecture_notes: string;
  api_endpoint_spec: string;
}

export interface APIResponse<T> {
  success: boolean;
  message: string;
  data: T;
  errors?: string[];
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface AvailabilityRule {
  id: number;
  doctor_id: number;
  day_of_week: number;
  start_time: string;
  end_time: string;
  slot_duration_mins: number;
  is_active: boolean;
}

export interface DoctorPublic {
  id: number;
  user_id: number;
  full_name: string;
  specialty_id?: number;
  specialty_name?: string;
  qualification: string;
  experience_years: number;
  fees: number;
  room_number?: string;
  bio?: string;
}

export interface SlotItem {
  start_time: string;
  end_time: string;
  display: string;
  is_booked: boolean;
  is_past: boolean;
  is_available: boolean;
}

export interface AppointmentOut {
  id: number;
  appointment_ref: string;
  patient_id: number;
  patient_ref: string;
  patient_name: string;
  doctor_id: number;
  doctor_name: string;
  specialty_name?: string;
  room_number?: string;
  booking_channel: string;
  date: string;
  start_time: string;
  end_time: string;
  status: string;
  intake_status: string;
  token_number?: string;
  reason?: string;
  encounter_id?: number;
  prescription_id?: number;
  prescription_status?: string;
  has_red_flags: boolean;
  active_kiosk_code_hint?: string | null;
  issued_kiosk_slip?: KioskVisitCodeSlip | null;
  created_at: string;
}

export interface WalkInPatient {
  patient_id: number;
  user_id: number;
  patient_ref: string;
  full_name: string;
  age: number;
  gender: string;
  preferred_language: string;
  contact_phone?: string;
  email: string;
}

export interface KioskVisitCodeSlip {
  code_id: number;
  appointment_id: number;
  appointment_ref: string;
  token_number?: string;
  kiosk_code: string;
  code_hint: string;
  patient_ref: string;
  patient_name: string;
  doctor_name: string;
  room_number?: string;
  date: string;
  start_time: string;
  expires_at: string;
}

export interface ReceptionQueueRow {
  appointment_id: number;
  appointment_ref: string;
  token_number?: string;
  patient_id: number;
  patient_ref: string;
  patient_name: string;
  doctor_id: number;
  doctor_name: string;
  specialty_name?: string;
  room_number?: string;
  booking_channel: string;
  date: string;
  start_time: string;
  end_time: string;
  status: string;
  intake_status: string;
  active_kiosk_code_id?: number;
  active_kiosk_code_hint?: string;
  prescription_id?: number;
  prescription_status?: string;
  has_red_flags: boolean;
}

export interface IntakeSessionOut {
  session_mode: 'kiosk_code' | 'online_patient';
  kiosk_token?: string | null;
  appointment_id: number;
  appointment_ref: string;
  token_number?: string | null;
  encounter_id: number;
  encounter_ref: string;
  intake_channel: string;
  intake_status: string;
  patient_id: number;
  patient_ref: string;
  patient_name: string;
  doctor_name: string;
  specialty_name?: string | null;
  room_number?: string | null;
  date: string;
  start_time: string;
  language: 'en' | 'hi';
  has_active_consent: boolean;
  summary_ready: boolean;
}

export interface DoctorQueueRow {
  appointment_id: number;
  appointment_ref: string;
  token_number?: string | null;
  date: string;
  start_time: string;
  end_time: string;
  status: string;
  intake_status: string;
  booking_channel: string;
  reason?: string | null;
  patient_id: number;
  patient_ref: string;
  patient_name: string;
  patient_age: number;
  patient_gender: string;
  preferred_language: string;
  encounter_id?: number | null;
  encounter_ref?: string | null;
  intake_channel?: string | null;
  encounter_status?: string | null;
  has_red_flags: boolean;
  summary_id?: number | null;
  summary_status?: string | null;
  generation_source?: string | null;
  chief_complaint_preview?: string | null;
  summary_delivered_at?: string | null;
  prescription_id?: number | null;
  prescription_status?: string | null;
  vitals?: AppointmentVitals | null;
}

export interface AppointmentVitals {
  id?: number;
  appointment_id?: number;
  systolic_bp?: number | null;
  diastolic_bp?: number | null;
  pulse_bpm?: number | null;
  temperature_f?: number | null;
  spo2_pct?: number | null;
  weight_kg?: number | null;
  height_cm?: number | null;
  respiratory_rate?: number | null;
  clinical_note?: string | null;
  recorded_by_name?: string;
  recorded_at?: string;
  updated_at?: string;
}

export interface QueueBoardItem {
  token_number: string;
  date: string;
  slot_time: string;
  doctor_name: string;
  specialty_name?: string | null;
  room_number?: string | null;
  status: string;
  intake_ready: boolean;
}

export interface PrescriptionItem {
  id?: number;
  medicine_name: string;
  dosage: string;
  frequency: string;
  duration: string;
  instructions?: string | null;
}

export interface PrescriptionOut {
  id: number;
  prescription_number: string;
  status: 'draft' | 'issued';
  appointment_id: number;
  appointment_ref: string;
  token_number?: string | null;
  appointment_date: string;
  encounter_id?: number | null;
  doctor_id: number;
  doctor_name: string;
  doctor_qualification: string;
  doctor_license_number: string;
  specialty_name?: string | null;
  room_number?: string | null;
  patient_id: number;
  patient_ref: string;
  patient_name: string;
  patient_age: number;
  patient_gender: string;
  blood_group?: string | null;
  diagnosis: string;
  notes?: string | null;
  follow_up_date?: string | null;
  issued_at?: string | null;
  created_at: string;
  updated_at: string;
  vitals?: AppointmentVitals | null;
  items: PrescriptionItem[];
}
