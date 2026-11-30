import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { AppProvider } from "../context/AppContext";
import { apiClient } from "../services/api";

function renderApp(initialEntries: string[]) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={initialEntries}>
        <AppProvider>
          <App />
        </AppProvider>
      </MemoryRouter>
    </QueryClientProvider>
  );
}

describe("Phase 8 Queue Display, Analytics, Integrations, Reception Appointments & PDF Export", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("renders public waiting-room queue display without any patient PII", async () => {
    vi.spyOn(apiClient, "get").mockImplementation(async (url: string) => {
      if (url === "/auth/me") {
        throw new Error("unauthenticated");
      }
      if (url === "/public/queue-display") {
        return {
          data: {
            success: true,
            message: "OK",
            data: {
              refresh_seconds: 15,
              last_updated_at: "2026-11-30T10:30:00Z",
              disclaimer: "Patient names, UHID, and clinical details are hidden for privacy.",
              entries: [
                {
                  department_code: "GEN_MED",
                  department_name: "General Medicine",
                  department_name_hi: "सामान्य चिकित्सा",
                  token_display: "GM-014",
                  doctor_name: "Dr. Aarav Sharma",
                  room_number: "OPD-101",
                  display_status: "Called",
                },
                {
                  department_code: "ENT",
                  department_name: "ENT",
                  department_name_hi: "ईएनटी",
                  token_display: "ENT-003",
                  doctor_name: "Dr. Meera Nair",
                  room_number: "OPD-201",
                  display_status: "Waiting",
                },
              ],
            },
          },
        };
      }
      throw new Error(`Unexpected GET ${url}`);
    });

    renderApp(["/queue-display"]);

    expect(await screen.findByText("OPD Waiting-Room Queue Display")).toBeInTheDocument();
    expect(await screen.findByText("GM-014")).toBeInTheDocument();
    expect(screen.getByText("ENT-003")).toBeInTheDocument();
    expect(screen.getByText(/Dr\. Aarav Sharma/)).toBeInTheDocument();
    expect(screen.queryByText(/MC-SYN/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Ramesh/i)).not.toBeInTheDocument();
  });

  it("loads analytics overview with filters and renders KPI sample size", async () => {
    const getSpy = vi.spyOn(apiClient, "get").mockImplementation(async (url: string) => {
      if (url === "/auth/me") {
        return {
          data: {
            success: true,
            message: "OK",
            data: {
              id: 5,
              username: "admin.demo",
              email: "admin@medicase.example",
              full_name: "Hospital Admin",
              role: "admin",
              is_active: true,
              last_login_at: null,
              doctor_profile: null,
            },
          },
        };
      }
      if (url === "/departments") {
        return {
          data: {
            success: true,
            message: "OK",
            data: [
              { id: 1, code: "GEN_MED", name: "General Medicine", name_hi: "सामान्य चिकित्सा", is_active: true },
              { id: 2, code: "ENT", name: "ENT", name_hi: "ईएनटी", is_active: true },
            ],
          },
        };
      }
      if (url === "/analytics/overview") {
        return {
          data: {
            success: true,
            message: "OK",
            data: {
              data_notice: "Real SQL database queries over synthetic demonstration records only.",
              sample_size_encounters: 6,
              total_synthetic_patients: 4,
              total_encounters: 6,
              appointments_count: 2,
              walk_in_encounters_count: 4,
              completed_interviews_count: 5,
              in_progress_interviews_count: 1,
              pending_doctor_reviews_count: 3,
              uploaded_documents_count: 2,
              ocr_status_breakdown: { corrected: 1, extracted: 1 },
              active_warning_events_count: 1,
              department_distribution: [
                { department_code: "GEN_MED", department_name: "General Medicine", department_name_hi: "सामान्य चिकित्सा", count: 4 },
                { department_code: "ENT", department_name: "ENT", department_name_hi: "ईएनटी", count: 2 },
              ],
              language_usage: { en: 4, hi: 2 },
              average_interview_completion_minutes: 7.4,
              interview_completion_sample_size: 5,
              encounters_by_day: [{ service_date: "2026-11-30", count: 6 }],
              summary_review_status: { pending_review: 2, signed: 1 },
              summary_generation_mode: { deterministic_demo: 3 },
            },
          },
        };
      }
      throw new Error(`Unexpected GET ${url}`);
    });

    renderApp(["/analytics"]);

    expect(await screen.findByText("OPD Analytics Dashboard")).toBeInTheDocument();
    expect(await screen.findByText("7.4 min")).toBeInTheDocument();
    expect(screen.getByText("n=6")).toBeInTheDocument();

    const deptSelect = screen.getByRole("combobox");
    fireEvent.change(deptSelect, { target: { value: "2" } });

    await waitFor(() => {
      expect(getSpy).toHaveBeenCalledWith("/analytics/overview", { params: { department_id: "2" } });
    });
  });

  it("displays integration status items honestly marked Not Connected", async () => {
    vi.spyOn(apiClient, "get").mockImplementation(async (url: string) => {
      if (url === "/auth/me") {
        return {
          data: {
            success: true,
            message: "OK",
            data: {
              id: 5,
              username: "admin.demo",
              email: "admin@medicase.example",
              full_name: "Hospital Admin",
              role: "admin",
              is_active: true,
              last_login_at: null,
              doctor_profile: null,
            },
          },
        };
      }
      if (url === "/integrations/status") {
        return {
          data: {
            success: true,
            message: "OK",
            data: {
              disclaimer: "External healthcare integrations are stubs only and NOT connected.",
              items: [
                { key: "abha_abdm", name: "ABHA / ABDM Sandbox", status: "Not Connected", label: "Not Connected — Demonstration Only", notes: "No health ID exchange." },
                { key: "hospital_his", name: "Hospital HIS / EMR", status: "Not Connected", label: "Not Connected — Demonstration Only", notes: "Standalone prototype." },
              ],
            },
          },
        };
      }
      throw new Error(`Unexpected GET ${url}`);
    });

    renderApp(["/integrations"]);

    expect(await screen.findByText("External Integration Status")).toBeInTheDocument();
    expect(screen.getByText("ABHA / ABDM Sandbox")).toBeInTheDocument();
    expect(screen.getAllByText(/Not Connected — Demonstration Only/i).length).toBeGreaterThanOrEqual(2);
  });

  it("books, confirms, and checks in an appointment into an OPD token in Reception", async () => {
    let apptsState = [
      {
        id: 11,
        appointment_code: "APT-2026-0011",
        patient_id: 1,
        patient_uhid: "MC-SYN-2026-0001",
        patient_name: "Ramesh Kumar (Synthetic)",
        department_id: 1,
        department_name: "General Medicine",
        doctor_id: 1,
        doctor_name: "Dr. Aarav Sharma",
        start_at: "2026-11-30T11:00:00Z",
        end_at: "2026-11-30T11:15:00Z",
        status: "scheduled",
        reason: "BP check",
        created_at: "2026-11-30T09:00:00Z",
      },
    ];

    vi.spyOn(apiClient, "get").mockImplementation(async (url: string) => {
      if (url === "/auth/me") {
        return {
          data: {
            success: true,
            message: "OK",
            data: {
              id: 2,
              username: "reception.demo",
              email: "rec@medicase.example",
              full_name: "OPD Receptionist",
              role: "receptionist",
              is_active: true,
              last_login_at: null,
              doctor_profile: null,
            },
          },
        };
      }
      if (url === "/departments") {
        return { data: { success: true, message: "OK", data: [{ id: 1, code: "GEN_MED", name: "General Medicine", name_hi: "सामान्य चिकित्सा", is_active: true }] } };
      }
      if (url === "/doctors") {
        return { data: { success: true, message: "OK", data: [{ id: 1, department_id: 1, full_name: "Dr. Aarav Sharma", qualification: "MD", consultation_room: "OPD-101", slot_duration_minutes: 15, is_available: true }] } };
      }
      if (url === "/patients") {
        return { data: { success: true, message: "OK", data: [{ id: 1, uhid: "MC-SYN-2026-0001", full_name: "Ramesh Kumar (Synthetic)", date_of_birth: null, age_years: 45, sex: "male", phone: "9000000001", address: null, preferred_language: "en", emergency_contact_name: null, emergency_contact_phone: null, is_synthetic: true, created_at: "2026-11-30T08:00:00Z" }] } };
      }
      if (url === "/encounters") {
        return { data: { success: true, message: "OK", data: [] } };
      }
      if (url === "/appointments") {
        return { data: { success: true, message: "OK", data: apptsState } };
      }
      throw new Error(`Unexpected GET ${url}`);
    });

    vi.spyOn(apiClient, "post").mockImplementation(async (url: string) => {
      if (url === "/appointments/11/confirm") {
        apptsState = [{ ...apptsState[0], status: "confirmed" }];
        return { data: { success: true, message: "OK", data: apptsState[0] } };
      }
      if (url === "/appointments/11/check-in") {
        apptsState = [{ ...apptsState[0], status: "checked_in" }];
        return {
          data: {
            success: true,
            message: "OK",
            data: {
              encounter: {
                id: 55,
                encounter_code: "ENC-2026-0055",
                patient_id: 1,
                patient_uhid: "MC-SYN-2026-0001",
                patient_name: "Ramesh Kumar (Synthetic)",
                department_id: 1,
                department_name: "General Medicine",
                department_name_hi: "सामान्य चिकित्सा",
                room_number: "OPD-101",
                doctor_id: 1,
                doctor_name: "Dr. Aarav Sharma",
                appointment_id: 11,
                encounter_type: "appointment",
                service_date: "2026-11-30",
                token_number: 12,
                token_display: "GM-012",
                status: "awaiting_kiosk",
                selected_language: "en",
                is_escalated: false,
                created_at: "2026-11-30T10:50:00Z",
              },
              visit_code_details: {
                visit_code_id: 99,
                encounter_id: 55,
                visit_code: "MC-8842-9910",
                qr_token: "qr-sample-token-55",
                expires_at: "2026-11-30T12:50:00Z",
                token_display: "GM-012",
              },
            },
          },
        };
      }
      throw new Error(`Unexpected POST ${url}`);
    });

    renderApp(["/reception"]);

    expect(await screen.findByText("APT-2026-0011")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /^Confirm$/i }));
    await waitFor(() => {
      expect(screen.getByText("confirmed")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /Check In -> Token/i }));
    expect(await screen.findByText("GM-012")).toBeInTheDocument();
    expect(screen.getByText("MC-8842-9910")).toBeInTheDocument();
  });

  it("triggers encounter PDF export download from Doctor Dashboard", async () => {
    const createUrlSpy = vi.fn().mockReturnValue("blob:medicase-test");
    const revokeUrlSpy = vi.fn();
    Object.defineProperty(URL, "createObjectURL", { writable: true, value: createUrlSpy });
    Object.defineProperty(URL, "revokeObjectURL", { writable: true, value: revokeUrlSpy });

    const getSpy = vi.spyOn(apiClient, "get").mockImplementation(async (url: string) => {
      if (url === "/auth/me") {
        return {
          data: {
            success: true,
            message: "OK",
            data: {
              id: 4,
              username: "dr.genmed",
              email: "dr.genmed@medicase.example",
              full_name: "Dr. Aarav Sharma",
              role: "doctor",
              is_active: true,
              last_login_at: null,
              doctor_profile: {
                id: 1,
                department_id: 1,
                registration_number: "SYN-1004",
                qualification: "MD",
                consultation_room: "OPD-101",
                slot_duration_minutes: 15,
                is_available: true,
              },
            },
          },
        };
      }
      if (url === "/doctor/queue") {
        return {
          data: {
            success: true,
            message: "OK",
            data: [
              {
                encounter_id: 91,
                encounter_code: "ENC-20261130-0091",
                token_display: "GM-091",
                patient_id: 1,
                patient_uhid: "MC-SYN-2026-0001",
                patient_name: "Ramesh Kumar (Synthetic)",
                department_id: 1,
                department_name: "General Medicine",
                department_name_hi: "सामान्य चिकित्सा",
                doctor_id: 1,
                status: "waiting_doctor",
                is_escalated: false,
                active_warning_count: 0,
                selected_language: "hi",
                created_at: "2026-11-30T10:00:00Z",
              },
            ],
          },
        };
      }
      if (url === "/departments") {
        return { data: { success: true, message: "OK", data: [{ id: 1, code: "GEN_MED", name: "General Medicine", name_hi: "सामान्य चिकित्सा" }] } };
      }
      if (url === "/doctor/encounters/91") {
        return {
          data: {
            success: true,
            message: "OK",
            data: {
              encounter_id: 91,
              encounter_code: "ENC-20261130-0091",
              token_display: "GM-091",
              status: "waiting_doctor",
              selected_language: "hi",
              department_id: 1,
              department_name: "General Medicine",
              department_name_hi: "सामान्य चिकित्सा",
              doctor_id: 1,
              is_escalated: false,
              service_date: "2026-11-30",
              patient: {
                id: 1,
                uhid: "MC-SYN-2026-0001",
                full_name: "Ramesh Kumar (Synthetic)",
                date_of_birth: "1972-05-14",
                age_years: 45,
                sex: "male",
                preferred_language: "hi",
                is_synthetic: true,
              },
              allergies: [],
              intake_answers: [],
              vitals: [],
              red_flag_events: [],
              documents: [],
              ai_drafts: [],
              clinical_notes: [],
              prescriptions: [],
              previous_encounters: [],
              follow_up_comparison: {
                has_previous_encounter: false,
                previous_encounter_code: null,
                previous_encounter_date: null,
                current_encounter_code: "ENC-20261130-0091",
                current_encounter_date: "2026-11-30",
                comparisons: [],
                doctor_interpretation_note: "No prior encounters.",
              },
            },
          },
        };
      }
      if (url === "/doctor/encounters/91/export-pdf") {
        return { data: new Blob(["%PDF-1.4"], { type: "application/pdf" }) };
      }
      throw new Error(`Unexpected GET ${url}`);
    });

    renderApp(["/doctor"]);

    expect(await screen.findByText("GM-091")).toBeInTheDocument();
    fireEvent.click(screen.getByText("GM-091"));

    const pdfBtn = await screen.findByRole("button", { name: /Export PDF/i });
    fireEvent.click(pdfBtn);

    await waitFor(() => {
      expect(getSpy).toHaveBeenCalledWith("/doctor/encounters/91/export-pdf", { responseType: "blob" });
    });
    expect(createUrlSpy).toHaveBeenCalled();
    expect(await screen.findByText(/Encounter summary PDF downloaded/i)).toBeInTheDocument();
  });
});
