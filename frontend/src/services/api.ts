import {
  APIResponse,
  PaginatedResponse,
  Patient,
  Encounter,
  EncounterDetail,
  Consent,
  MedicalDocument,
  DocumentExtraction,
  ClinicalSummary,
  AnalyticsResponse,
  IntegrationModuleStatus,
  InterviewAnswer,
  RedFlagAlert,
  Specialty,
  TokenResponse,
  UserOut,
  AdminOverview,
  AdminDoctorRow,
  AdminUserRow,
  AvailabilityRule,
  DoctorPublic,
  SlotItem,
  AppointmentOut,
  WalkInPatient,
  KioskVisitCodeSlip,
  ReceptionQueueRow,
  IntakeSessionOut,
  DoctorQueueRow,
  PrescriptionItem,
  PrescriptionOut,
  AppointmentVitals,
  QueueBoardItem,
} from '../types';

const rawApiBase = (import.meta.env.VITE_API_BASE_URL || '/api/v1').replace(/\/+$/, '');
const API_BASE = rawApiBase.endsWith('/api/v1') ? rawApiBase : `${rawApiBase}/api/v1`;
const KIOSK_TOKEN_STORAGE_KEY = 'medicare_kiosk_token';

let authToken: string | null = null;
let kioskToken: string | null =
  typeof sessionStorage !== 'undefined' ? sessionStorage.getItem(KIOSK_TOKEN_STORAGE_KEY) : null;

export function setAuthToken(token: string | null) {
  authToken = token;
}

export function setKioskToken(token: string | null) {
  kioskToken = token;
  if (typeof sessionStorage !== 'undefined') {
    if (token) {
      sessionStorage.setItem(KIOSK_TOKEN_STORAGE_KEY, token);
    } else {
      sessionStorage.removeItem(KIOSK_TOKEN_STORAGE_KEY);
    }
  }
}

export function hasActiveKioskToken(): boolean {
  return Boolean(kioskToken);
}

function buildHeaders(extra?: Record<string, string>, useKiosk = false): Record<string, string> {
  const headers: Record<string, string> = { ...(extra || {}) };
  const bearer = useKiosk && kioskToken ? kioskToken : authToken;
  if (bearer) {
    headers['Authorization'] = `Bearer ${bearer}`;
  }
  return headers;
}

async function apiFetch(input: string, init: RequestInit = {}, useKiosk = false): Promise<Response> {
  const headers = buildHeaders(init.headers as Record<string, string> | undefined, useKiosk);
  return fetch(input, { ...init, headers });
}

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let errMessage = `HTTP error ${res.status}: ${res.statusText}`;
    try {
      const errJson = await res.json();
      if (errJson.detail) {
        errMessage = typeof errJson.detail === 'string' ? errJson.detail : JSON.stringify(errJson.detail);
      } else if (errJson.message) {
        errMessage = errJson.message;
      }
    } catch {
      // ignore
    }
    throw new Error(errMessage);
  }
  const json: APIResponse<T> = await res.json();
  return json.data;
}

export const api = {
  // Auth & Specialties
  getSpecialties: async (): Promise<Specialty[]> => {
    const res = await apiFetch(`${API_BASE}/auth/specialties`);
    return handleResponse<Specialty[]>(res);
  },
  login: async (data: { email: string; password: string }): Promise<TokenResponse> => {
    const res = await fetch(`${API_BASE}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse<TokenResponse>(res);
  },
  registerPatientAccount: async (data: any): Promise<TokenResponse> => {
    const res = await fetch(`${API_BASE}/auth/register/patient`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse<TokenResponse>(res);
  },
  registerDoctorAccount: async (data: any): Promise<UserOut> => {
    const res = await fetch(`${API_BASE}/auth/register/doctor`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse<UserOut>(res);
  },
  getMe: async (): Promise<UserOut> => {
    const res = await apiFetch(`${API_BASE}/auth/me`);
    return handleResponse<UserOut>(res);
  },
  changePassword: async (data: { current_password: string; new_password: string }): Promise<UserOut> => {
    const res = await apiFetch(`${API_BASE}/auth/change-password`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse<UserOut>(res);
  },

  // SuperAdmin
  getAdminOverview: async (): Promise<AdminOverview> => {
    const res = await apiFetch(`${API_BASE}/admin/overview`);
    return handleResponse<AdminOverview>(res);
  },
  createReceptionist: async (data: {
    email: string;
    full_name: string;
    password: string;
    must_change_password?: boolean;
  }): Promise<AdminUserRow> => {
    const res = await apiFetch(`${API_BASE}/admin/receptionists`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse<AdminUserRow>(res);
  },
  approveDoctor: async (doctorProfileId: number): Promise<AdminDoctorRow> => {
    const res = await apiFetch(`${API_BASE}/admin/doctors/${doctorProfileId}/approve`, { method: 'POST' });
    return handleResponse<AdminDoctorRow>(res);
  },
  rejectDoctor: async (doctorProfileId: number): Promise<AdminDoctorRow> => {
    const res = await apiFetch(`${API_BASE}/admin/doctors/${doctorProfileId}/reject`, { method: 'POST' });
    return handleResponse<AdminDoctorRow>(res);
  },
  toggleUserActive: async (userId: number): Promise<AdminUserRow> => {
    const res = await apiFetch(`${API_BASE}/admin/users/${userId}/toggle-active`, { method: 'POST' });
    return handleResponse<AdminUserRow>(res);
  },
  deleteUser: async (userId: number): Promise<{ deleted_user_id: number }> => {
    const res = await apiFetch(`${API_BASE}/admin/users/${userId}`, { method: 'DELETE' });
    return handleResponse<{ deleted_user_id: number }>(res);
  },

  // Health & Integrations
  getHealth: async () => {
    const res = await fetch(`${API_BASE}/health`);
    return handleResponse<any>(res);
  },
  getIntegrationsStatus: async (): Promise<IntegrationModuleStatus[]> => {
    const res = await fetch(`${API_BASE}/integrations/status`);
    return handleResponse<IntegrationModuleStatus[]>(res);
  },

  // Patients
  registerPatient: async (data: Partial<Patient>): Promise<Patient> => {
    const res = await apiFetch(`${API_BASE}/patients`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse<Patient>(res);
  },
  getPatient: async (id: number): Promise<Patient> => {
    const res = await apiFetch(`${API_BASE}/patients/${id}`, {}, true);
    return handleResponse<Patient>(res);
  },
  listPatients: async (page = 1, pageSize = 20): Promise<PaginatedResponse<Patient>> => {
    const res = await apiFetch(`${API_BASE}/patients?page=${page}&page_size=${pageSize}`);
    return handleResponse<PaginatedResponse<Patient>>(res);
  },

  // Encounters
  createEncounter: async (data: { patient_id: number; language: string }): Promise<Encounter> => {
    const res = await apiFetch(`${API_BASE}/encounters`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    }, true);
    return handleResponse<Encounter>(res);
  },
  getEncounter: async (id: number): Promise<EncounterDetail> => {
    const res = await apiFetch(`${API_BASE}/encounters/${id}`, {}, true);
    return handleResponse<EncounterDetail>(res);
  },
  listEncounters: async (params?: {
    page?: number;
    pageSize?: number;
    status?: string;
    language?: string;
    hasRedFlags?: boolean;
    search?: string;
  }): Promise<PaginatedResponse<Encounter>> => {
    const query = new URLSearchParams();
    if (params?.page) query.append('page', params.page.toString());
    if (params?.pageSize) query.append('page_size', params.pageSize.toString());
    if (params?.status) query.append('status', params.status);
    if (params?.language) query.append('language', params.language);
    if (params?.hasRedFlags !== undefined) query.append('has_red_flags', params.hasRedFlags.toString());
    if (params?.search) query.append('search', params.search);

    const res = await apiFetch(`${API_BASE}/encounters?${query.toString()}`);
    return handleResponse<PaginatedResponse<Encounter>>(res);
  },
  completeEncounter: async (id: number): Promise<Encounter> => {
    const res = await apiFetch(`${API_BASE}/encounters/${id}/complete`, { method: 'POST' }, true);
    return handleResponse<Encounter>(res);
  },

  // Consents
  grantConsent: async (data: {
    patient_id: number;
    encounter_id?: number;
    consent_type: string;
    language: string;
    consent_text: string;
  }): Promise<Consent> => {
    const res = await apiFetch(`${API_BASE}/consents`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    }, true);
    return handleResponse<Consent>(res);
  },
  withdrawConsent: async (id: number, reason?: string): Promise<Consent> => {
    const res = await apiFetch(`${API_BASE}/consents/${id}/withdraw`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ withdrawal_reason: reason }),
    }, true);
    return handleResponse<Consent>(res);
  },
  getPatientConsents: async (patientId: number): Promise<Consent[]> => {
    const res = await apiFetch(`${API_BASE}/consents/patient/${patientId}`, {}, true);
    return handleResponse<Consent[]>(res);
  },

  // Interviews
  getInterviewFlow: async (language = 'en') => {
    const res = await fetch(`${API_BASE}/interviews/flow?language=${language}`);
    return handleResponse<any[]>(res);
  },
  submitInterviewAnswers: async (
    encounterId: number,
    answers: Array<{
      section: string;
      question_id: string;
      question_text_en: string;
      question_text_hi: string;
      answer_value: string;
      input_method?: string;
      confidence_score?: number;
    }>,
    clearedQuestionIds: string[] = []
  ): Promise<{ saved_count: number; red_flag_evaluation: { has_red_flags: boolean; alerts: RedFlagAlert[] }; answers: InterviewAnswer[] }> => {
    const res = await apiFetch(`${API_BASE}/interviews/answers`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        encounter_id: encounterId,
        answers,
        cleared_question_ids: clearedQuestionIds,
      }),
    }, true);
    return handleResponse(res);
  },
  getEncounterAnswers: async (encounterId: number): Promise<InterviewAnswer[]> => {
    const res = await apiFetch(`${API_BASE}/interviews/encounters/${encounterId}/answers`, {}, true);
    return handleResponse<InterviewAnswer[]>(res);
  },

  // Documents & OCR
  uploadDocument: async (encounterId: number, docType: string, file: File): Promise<MedicalDocument> => {
    const formData = new FormData();
    formData.append('encounter_id', encounterId.toString());
    formData.append('doc_type', docType);
    formData.append('file', file);

    const res = await apiFetch(`${API_BASE}/documents/upload`, {
      method: 'POST',
      body: formData,
    }, true);
    return handleResponse<MedicalDocument>(res);
  },
  saveExtraction: async (documentId: number, rawText: string, confidence?: number, editedBy = 'patient'): Promise<DocumentExtraction> => {
    const formData = new FormData();
    formData.append('raw_text', rawText);
    if (confidence !== undefined) formData.append('confidence', confidence.toString());
    formData.append('edited_by', editedBy);

    const res = await apiFetch(`${API_BASE}/documents/${documentId}/extractions`, {
      method: 'POST',
      body: formData,
    }, true);
    return handleResponse<DocumentExtraction>(res);
  },
  updateExtraction: async (extractionId: number, editedText: string, editedBy = 'clinician'): Promise<DocumentExtraction> => {
    const res = await apiFetch(`${API_BASE}/documents/extractions/${extractionId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ edited_text: editedText, edited_by: editedBy }),
    }, true);
    return handleResponse<DocumentExtraction>(res);
  },
  getEncounterDocuments: async (encounterId: number): Promise<MedicalDocument[]> => {
    const res = await apiFetch(`${API_BASE}/documents/encounters/${encounterId}`, {}, true);
    return handleResponse<MedicalDocument[]>(res);
  },

  // Clinical Summaries
  generateSummary: async (encounterId: number, force = false): Promise<ClinicalSummary> => {
    const res = await apiFetch(`${API_BASE}/summaries/encounters/${encounterId}/generate?force=${force}`, {
      method: 'POST',
    }, true);
    return handleResponse<ClinicalSummary>(res);
  },
  getSummary: async (encounterId: number): Promise<ClinicalSummary> => {
    const res = await apiFetch(`${API_BASE}/summaries/encounters/${encounterId}`, {}, true);
    return handleResponse<ClinicalSummary>(res);
  },
  reviewSummary: async (
    encounterId: number,
    data: {
      action: 'review' | 'amend';
      reviewed_by: string;
      clinician_notes?: string;
      amended_summary?: any;
      change_summary?: string;
    }
  ): Promise<ClinicalSummary> => {
    const res = await apiFetch(`${API_BASE}/summaries/encounters/${encounterId}/review`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse<ClinicalSummary>(res);
  },

  // Analytics
  getDashboardAnalytics: async (): Promise<AnalyticsResponse> => {
    const res = await fetch(`${API_BASE}/analytics/dashboard`);
    return handleResponse<AnalyticsResponse>(res);
  },

  // Doctors, Availability & Appointments (Phase 3)
  listPublicDoctors: async (params?: { specialtyId?: number; search?: string }): Promise<DoctorPublic[]> => {
    const query = new URLSearchParams();
    if (params?.specialtyId) query.append('specialty_id', params.specialtyId.toString());
    if (params?.search) query.append('search', params.search);
    const qs = query.toString();
    const res = await fetch(`${API_BASE}/appointments/doctors${qs ? `?${qs}` : ''}`);
    return handleResponse<DoctorPublic[]>(res);
  },
  getDoctorSlots: async (doctorId: number, dateStr: string): Promise<SlotItem[]> => {
    const res = await fetch(`${API_BASE}/appointments/doctors/${doctorId}/slots?date=${encodeURIComponent(dateStr)}`);
    return handleResponse<SlotItem[]>(res);
  },
  getMyAvailability: async (): Promise<AvailabilityRule[]> => {
    const res = await apiFetch(`${API_BASE}/appointments/doctors/my/availability`);
    return handleResponse<AvailabilityRule[]>(res);
  },
  addMyAvailability: async (data: {
    day_of_week: number;
    start_time: string;
    end_time: string;
    slot_duration_mins: number;
  }): Promise<AvailabilityRule> => {
    const res = await apiFetch(`${API_BASE}/appointments/doctors/my/availability`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse<AvailabilityRule>(res);
  },
  toggleMyAvailability: async (ruleId: number): Promise<AvailabilityRule> => {
    const res = await apiFetch(`${API_BASE}/appointments/doctors/my/availability/${ruleId}/toggle`, {
      method: 'PATCH',
    });
    return handleResponse<AvailabilityRule>(res);
  },
  deleteMyAvailability: async (ruleId: number): Promise<{ deleted_id: number }> => {
    const res = await apiFetch(`${API_BASE}/appointments/doctors/my/availability/${ruleId}`, {
      method: 'DELETE',
    });
    return handleResponse<{ deleted_id: number }>(res);
  },
  bookAppointment: async (data: {
    doctor_id: number;
    date: string;
    start_time: string;
    reason?: string;
    issue_kiosk_code?: boolean;
  }): Promise<AppointmentOut> => {
    const res = await apiFetch(`${API_BASE}/appointments/book`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse<AppointmentOut>(res);
  },
  patientIssueKioskCode: async (appointmentId: number): Promise<KioskVisitCodeSlip> => {
    const res = await apiFetch(`${API_BASE}/appointments/${appointmentId}/kiosk-code`, {
      method: 'POST',
    });
    return handleResponse<KioskVisitCodeSlip>(res);
  },
  listMyAppointments: async (): Promise<AppointmentOut[]> => {
    const res = await apiFetch(`${API_BASE}/appointments/my`);
    return handleResponse<AppointmentOut[]>(res);
  },
  cancelAppointment: async (appointmentId: number): Promise<AppointmentOut> => {
    const res = await apiFetch(`${API_BASE}/appointments/${appointmentId}/cancel`, {
      method: 'POST',
    });
    return handleResponse<AppointmentOut>(res);
  },

  // Reception Desk (Phase 3)
  receptionSearchPatients: async (q?: string): Promise<WalkInPatient[]> => {
    const qs = q ? `?q=${encodeURIComponent(q)}` : '';
    const res = await apiFetch(`${API_BASE}/reception/patients${qs}`);
    return handleResponse<WalkInPatient[]>(res);
  },
  receptionRegisterWalkIn: async (data: {
    full_name: string;
    age: number;
    gender: string;
    preferred_language: string;
    contact_phone?: string;
    blood_group?: string;
    email?: string;
    temporary_password: string;
  }): Promise<WalkInPatient> => {
    const res = await apiFetch(`${API_BASE}/reception/patients/walkin`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse<WalkInPatient>(res);
  },
  receptionListQueue: async (dateStr?: string): Promise<ReceptionQueueRow[]> => {
    const qs = dateStr ? `?date=${encodeURIComponent(dateStr)}` : '';
    const res = await apiFetch(`${API_BASE}/reception/appointments${qs}`);
    return handleResponse<ReceptionQueueRow[]>(res);
  },
  receptionBookAppointment: async (data: {
    patient_id: number;
    doctor_id: number;
    date: string;
    start_time: string;
    reason?: string;
    issue_kiosk_code: boolean;
  }): Promise<{ appointment_id: number; kiosk_code_slip?: KioskVisitCodeSlip }> => {
    const res = await apiFetch(`${API_BASE}/reception/appointments`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse<{ appointment_id: number; kiosk_code_slip?: KioskVisitCodeSlip }>(res);
  },
  receptionIssueKioskCode: async (appointmentId: number): Promise<KioskVisitCodeSlip> => {
    const res = await apiFetch(`${API_BASE}/reception/appointments/${appointmentId}/kiosk-code`, {
      method: 'POST',
    });
    return handleResponse<KioskVisitCodeSlip>(res);
  },
  receptionRevokeKioskCode: async (codeId: number): Promise<{ revoked_code_id: number }> => {
    const res = await apiFetch(`${API_BASE}/reception/kiosk-codes/${codeId}/revoke`, {
      method: 'POST',
    });
    return handleResponse<{ revoked_code_id: number }>(res);
  },

  // Dual Intake & Hospital Kiosk Machine (Phase 4)
  startStandaloneKiosk: async (data: Partial<Patient>): Promise<IntakeSessionOut> => {
    const res = await fetch(`${API_BASE}/kiosk/standalone`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse<IntakeSessionOut>(res);
  },
  startOnlineAppointmentIntake: async (appointmentId: number, language?: string): Promise<IntakeSessionOut> => {
    const qs = language ? `?language=${encodeURIComponent(language)}` : '';
    const res = await apiFetch(`${API_BASE}/appointments/${appointmentId}/start-intake${qs}`, {
      method: 'POST',
    });
    return handleResponse<IntakeSessionOut>(res);
  },
  redeemKioskCode: async (code: string, language = 'en'): Promise<IntakeSessionOut> => {
    const res = await fetch(`${API_BASE}/kiosk/redeem`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ code, language }),
    });
    return handleResponse<IntakeSessionOut>(res);
  },
  getKioskSession: async (): Promise<IntakeSessionOut> => {
    const res = await apiFetch(`${API_BASE}/kiosk/session`, {}, true);
    return handleResponse<IntakeSessionOut>(res);
  },

  // Doctor Consultation Queue (Phase 4)
  getDoctorConsultationQueue: async (params?: {
    date?: string;
    status?: string;
    intake_status?: string;
    has_red_flags?: boolean;
    search?: string;
  }): Promise<DoctorQueueRow[]> => {
    const query = new URLSearchParams();
    if (params?.date) query.append('date', params.date);
    if (params?.status) query.append('status', params.status);
    if (params?.intake_status) query.append('intake_status', params.intake_status);
    if (params?.has_red_flags !== undefined) query.append('has_red_flags', String(params.has_red_flags));
    if (params?.search) query.append('search', params.search);
    const qs = query.toString();
    const res = await apiFetch(`${API_BASE}/consultations/doctor/queue${qs ? `?${qs}` : ''}`);
    return handleResponse<DoctorQueueRow[]>(res);
  },
  startConsultation: async (appointmentId: number): Promise<DoctorQueueRow> => {
    const res = await apiFetch(`${API_BASE}/consultations/${appointmentId}/start`, {
      method: 'POST',
    });
    return handleResponse<DoctorQueueRow>(res);
  },
  completeConsultation: async (appointmentId: number): Promise<DoctorQueueRow> => {
    const res = await apiFetch(`${API_BASE}/consultations/${appointmentId}/complete`, {
      method: 'POST',
    });
    return handleResponse<DoctorQueueRow>(res);
  },

  // Digital Prescriptions & ReportLab PDF (Phase 5)
  getMyPrescriptions: async (): Promise<PrescriptionOut[]> => {
    const res = await apiFetch(`${API_BASE}/prescriptions/my`);
    return handleResponse<PrescriptionOut[]>(res);
  },
  getDoctorPrescriptions: async (): Promise<PrescriptionOut[]> => {
    const res = await apiFetch(`${API_BASE}/prescriptions/doctor/my`);
    return handleResponse<PrescriptionOut[]>(res);
  },
  getAppointmentPrescription: async (appointmentId: number): Promise<PrescriptionOut> => {
    const res = await apiFetch(`${API_BASE}/prescriptions/appointment/${appointmentId}`);
    return handleResponse<PrescriptionOut>(res);
  },
  saveOrIssuePrescription: async (
    appointmentId: number,
    data: {
      diagnosis: string;
      notes?: string;
      follow_up_date?: string | null;
      items: PrescriptionItem[];
      action: 'draft' | 'issue';
    }
  ): Promise<PrescriptionOut> => {
    const res = await apiFetch(`${API_BASE}/prescriptions/appointment/${appointmentId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse<PrescriptionOut>(res);
  },
  getPrescriptionById: async (prescriptionId: number): Promise<PrescriptionOut> => {
    const res = await apiFetch(`${API_BASE}/prescriptions/${prescriptionId}`);
    return handleResponse<PrescriptionOut>(res);
  },
  openPrescriptionPdf: async (prescriptionId: number, rxNumber?: string): Promise<void> => {
    const res = await apiFetch(`${API_BASE}/prescriptions/${prescriptionId}/pdf`);
    if (!res.ok) {
      let msg = `Unable to generate PDF (${res.status})`;
      try {
        const j = await res.json();
        if (j?.detail) msg = j.detail;
      } catch {
        // ignore
      }
      throw new Error(msg);
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const popup = window.open(url, '_blank', 'noopener,noreferrer');
    if (!popup) {
      const a = document.createElement('a');
      a.href = url;
      a.download = `${rxNumber || `prescription-${prescriptionId}`}.pdf`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
    }
    setTimeout(() => URL.revokeObjectURL(url), 60000);
  },

  // OPD Vitals & Waiting-Room Token Board
  getQueueBoard: async (dateStr?: string): Promise<QueueBoardItem[]> => {
    const qs = dateStr ? `?date=${encodeURIComponent(dateStr)}` : '';
    const res = await fetch(`${API_BASE}/appointments/queue-board${qs}`);
    return handleResponse<QueueBoardItem[]>(res);
  },
  getAppointmentVitals: async (appointmentId: number): Promise<AppointmentVitals | null> => {
    const res = await apiFetch(`${API_BASE}/consultations/${appointmentId}/vitals`);
    return handleResponse<AppointmentVitals | null>(res);
  },
  saveAppointmentVitals: async (
    appointmentId: number,
    data: Partial<AppointmentVitals>
  ): Promise<AppointmentVitals> => {
    const res = await apiFetch(`${API_BASE}/consultations/${appointmentId}/vitals`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse<AppointmentVitals>(res);
  },
};

