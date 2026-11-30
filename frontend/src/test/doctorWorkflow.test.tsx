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

describe("Phase 7 Doctor Consultation, AI Demo Summary, Follow-Up & Allergy Cross-Check", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("displays demo summary fallback, follow-up BP comparison, and allergy conflict warnings", async () => {
    vi.spyOn(apiClient, "get").mockImplementation(async (url: string) => {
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
                qualification: "MD General Medicine",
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
        return {
          data: {
            success: true,
            message: "OK",
            data: [{ id: 1, code: "GEN_MED", name: "General Medicine", name_hi: "सामान्य चिकित्सा" }],
          },
        };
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
              service_date: "2026-11-30",
              status: "called",
              is_escalated: false,
              department_id: 1,
              department_name: "General Medicine",
              department_name_hi: "सामान्य चिकित्सा",
              selected_language: "hi",
              patient: {
                id: 1,
                uhid: "MC-SYN-2026-0001",
                full_name: "Ramesh Kumar (Synthetic)",
                date_of_birth: "1972-05-14",
                age_years: 54,
                sex: "male",
                preferred_language: "hi",
                is_synthetic: true,
              },
              allergies: [
                { id: 1, allergen_name: "Penicillin", reaction: "Rash", severity: "moderate", source: "patient_reported", is_active: true },
              ],
              intake_answers: [],
              vitals: [],
              red_flag_events: [],
              documents: [],
              ai_drafts: [
                {
                  id: 12,
                  encounter_id: 91,
                  version: 1,
                  draft_content_json: {
                    patient_reference: "MC-SYN-2026-0001",
                    encounter_reference: "ENC-20261130-0091",
                    chief_complaint: { text: "BP check", provenance: "Patient-reported" },
                    history_of_present_illness: { text: "Follow-up visit.", provenance: "Demo-organized" },
                    relevant_medical_history: { text: "Penicillin allergy.", provenance: "Patient-reported" },
                    surgical_history: { text: "None reported.", provenance: "Patient-reported" },
                    current_medications_reported: { items: [], raw_text: null, provenance: "Patient-reported" },
                    allergies_reported: { items: [], provenance: "Patient-reported" },
                    family_and_personal_history: { text: "Not provided.", provenance: "Patient-reported" },
                    review_of_systems: [],
                    vitals: {},
                    investigations_and_document_findings: [],
                    unanswered_fields: [],
                    conflicting_information: [],
                    items_requiring_doctor_verification: ["Review draft before sign-off."],
                    emergency_warning_flags: [],
                    generation_timestamp: "2026-11-30T10:10:00Z",
                    summary_status: "draft",
                    generation_mode: "deterministic_demo",
                    generation_label: "Demo Summary — Not AI Generated (Requires Doctor Review)",
                    source_provenance: {},
                  },
                  generation_mode: "deterministic_demo",
                  model_id: "deterministic-fallback-v1",
                  prompt_version: "case-summary-v1",
                  schema_version: "summary-schema-v1",
                  processing_status: "fallback_completed",
                  error_message: null,
                  processing_timestamp: "2026-11-30T10:10:00Z",
                  review_status: "draft",
                  reviewer_user_id: null,
                  review_timestamp: null,
                },
              ],
              clinical_notes: [],
              prescriptions: [],
              previous_encounters: [],
              follow_up_comparison: {
                has_previous_encounter: true,
                previous_encounter_code: "ENC-SYN-HIST-0001",
                previous_encounter_date: "2026-11-16",
                current_encounter_code: "ENC-20261130-0091",
                current_encounter_date: "2026-11-30",
                comparisons: [
                  {
                    metric: "blood_pressure",
                    label: "Blood Pressure",
                    unit: "mmHg",
                    previous_value: "148/92",
                    current_value: "130/84",
                    numeric_difference: -18,
                    previous_measured_at: null,
                    current_measured_at: null,
                    previous_source: "staff_triage",
                    current_source: "staff_triage",
                  },
                ],
                doctor_interpretation_note: "Objective value comparison only.",
              },
            },
          },
        };
      }
      throw new Error(`Unexpected GET ${url}`);
    });

    const postSpy = vi.spyOn(apiClient, "post").mockImplementation(async (url: string) => {
      if (url === "/doctor/encounters/91/prescriptions/allergy-check") {
        return {
          data: {
            success: true,
            message: "OK",
            data: {
              allergy_check_status: "potential_conflict_detected",
              requires_doctor_review: true,
              warnings: [
                {
                  medicine_name: "Augmentin 625mg",
                  mapped_ingredient: "Amoxicillin + Clavulanic Acid",
                  allergen_group: "penicillin_beta_lactam",
                  matched_allergy_id: 1,
                  matched_allergen_name: "Penicillin",
                  matched_reaction: "Rash",
                  warning_type: "conflict_detected",
                  message: "Potential allergy conflict with Penicillin.",
                },
              ],
              disclaimer: "Prototype consistency check only.",
            },
          },
        };
      }
      throw new Error(`Unexpected POST ${url}`);
    });

    renderApp(["/doctor"]);

    expect(await screen.findByText("GM-091")).toBeInTheDocument();
    fireEvent.click(screen.getByText("GM-091"));

    // Shows clear deterministic Demo Summary label
    expect(
      await screen.findByText("Demo Summary — Not AI Generated (Requires Doctor Review)")
    ).toBeInTheDocument();

    // Follow-up comparison tab displays 148/92 -> 130/84 (-18)
    fireEvent.click(screen.getByRole("tab", { name: "Follow-Up Comparison" }));
    expect(await screen.findByText("148/92")).toBeInTheDocument();
    expect(screen.getByText("130/84")).toBeInTheDocument();

    // Prescription & allergy cross-check tab displays potential conflict warning
    fireEvent.click(screen.getByRole("tab", { name: "Prescription & Allergies" }));
    fireEvent.click(screen.getByRole("button", { name: "Run Allergy Cross-Check" }));

    await waitFor(() => {
      expect(postSpy).toHaveBeenCalledWith(
        "/doctor/encounters/91/prescriptions/allergy-check",
        expect.anything()
      );
    });
    expect(await screen.findByText(/potential_conflict_detected/i)).toBeInTheDocument();
  });
});
