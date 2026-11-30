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

describe("Phase 5 Nurse Triage & Warning Dashboard", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("displays triage queue, records vitals, and resolves triggered demo warnings", async () => {
    let warningState = "active";

    vi.spyOn(apiClient, "get").mockImplementation(async (url: string) => {
      if (url === "/auth/me") {
        return {
          data: {
            success: true,
            message: "OK",
            data: {
              id: 3,
              username: "nurse.demo",
              email: "nurse.demo@medicase.example",
              full_name: "Suman Verma (Demo Triage Nurse)",
              role: "triage_nurse",
              is_active: true,
              last_login_at: null,
              doctor_profile: null,
            },
          },
        };
      }
      if (url === "/triage/queue") {
        return {
          data: {
            success: true,
            message: "OK",
            data: [
              {
                encounter_id: 11,
                encounter_code: "ENC-20261130-0011",
                token_display: "GM-011",
                patient_id: 1,
                patient_uhid: "MC-SYN-2026-0001",
                patient_name: "Ramesh Kumar (Synthetic)",
                department_id: 1,
                department_name: "General Medicine",
                department_name_hi: "सामान्य चिकित्सा",
                status: "intake_completed",
                is_escalated: warningState === "escalated",
                active_warning_count: warningState === "active" ? 1 : 0,
                vitals_count: 1,
                selected_language: "hi",
                created_at: "2026-11-30T10:00:00Z",
              },
            ],
          },
        };
      }
      if (url === "/triage/encounters/11") {
        return {
          data: {
            success: true,
            message: "OK",
            data: {
              encounter_id: 11,
              encounter_code: "ENC-20261130-0011",
              token_display: "GM-011",
              status: "waiting_doctor",
              is_escalated: warningState === "escalated",
              escalated_at: null,
              patient_id: 1,
              patient_uhid: "MC-SYN-2026-0001",
              patient_name: "Ramesh Kumar (Synthetic)",
              age_years: 54,
              sex: "male",
              department_name: "General Medicine",
              department_name_hi: "सामान्य चिकित्सा",
              selected_language: "hi",
              intake_answers: [],
              vitals: [],
              red_flag_events: [
                {
                  id: 77,
                  encounter_id: 11,
                  rule_id: "DEMO_LOW_SPO2",
                  rule_version: "demo-vitals-v1",
                  rule_category: "vital_threshold",
                  severity: "high",
                  title: "SpO2 below 92% (Demo Rule)",
                  title_hi: null,
                  matched_input_json: { metric: "spo2_percent", measured_value: 89 },
                  is_demo_rule: true,
                  resolution_state: warningState,
                  acknowledged_by_user_id: null,
                  acknowledged_by_name: null,
                  acknowledged_at: null,
                  override_reason: null,
                  triggered_at: "2026-11-30T10:05:00Z",
                },
              ],
              vital_warning_rules: {},
              safety_disclaimer:
                "Demonstration warning rules only; not validated clinical triage thresholds.",
            },
          },
        };
      }
      throw new Error(`Unexpected GET ${url}`);
    });

    const postSpy = vi.spyOn(apiClient, "post").mockImplementation(async (url: string) => {
      if (url === "/triage/encounters/11/vitals") {
        return {
          data: {
            success: true,
            message: "OK",
            data: {
              vital: { id: 1 },
              triggered_warnings: [{ id: 77, rule_id: "DEMO_LOW_SPO2" }],
              encounter_status: "waiting_doctor",
              safety_note: "Demonstration warning rules only.",
            },
          },
        };
      }
      if (url === "/triage/red-flags/77/resolve") {
        warningState = "escalated";
        return { data: { success: true, message: "OK", data: { id: 77, resolution_state: "escalated" } } };
      }
      throw new Error(`Unexpected POST ${url}`);
    });

    renderApp(["/nurse"]);

    expect(await screen.findByText("GM-011")).toBeInTheDocument();
    fireEvent.click(screen.getByText("GM-011"));

    expect(await screen.findByText("SpO2 below 92% (Demo Rule)")).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("SpO2 (%)"), { target: { value: "89" } });
    fireEvent.click(screen.getByRole("button", { name: "Save Vital Measurements" }));

    await waitFor(() => {
      expect(postSpy).toHaveBeenCalledWith(
        "/triage/encounters/11/vitals",
        expect.objectContaining({ spo2_percent: 89 })
      );
    });

    fireEvent.click(screen.getByRole("button", { name: "Escalate Priority" }));
    await waitFor(() => {
      expect(postSpy).toHaveBeenCalledWith(
        "/triage/red-flags/77/resolve",
        expect.objectContaining({ action: "escalate" })
      );
    });
  });
});
