import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { AppProvider } from "../context/AppContext";
import { apiClient } from "../services/api";

function renderAppAt(initialEntries: string[]) {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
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

const SAMPLE_TEMPLATE_SCHEMA = {
  department_code: "GEN_MED",
  version: 1,
  common_questions: [
    {
      key: "chief_complaint",
      section: "present_illness",
      type: "multi_choice_with_text",
      required: true,
      label_en: "What is your main health concern today?",
      label_hi: "आज आपकी मुख्य स्वास्थ्य समस्या क्या है?",
      chips: [
        { value: "fever_chills", en: "Fever & Chills", hi: "बुखार और ठंड लगना" },
        { value: "chest_pain", en: "Chest Pain / Discomfort", hi: "सीने में दर्द" },
      ],
    },
    {
      key: "onset",
      section: "present_illness",
      type: "single_choice",
      required: true,
      label_en: "How did this problem start?",
      label_hi: "यह समस्या कैसे शुरू हुई?",
      options: [{ value: "sudden", en: "Sudden", hi: "अचानक" }],
    },
    {
      key: "duration",
      section: "present_illness",
      type: "text_with_chips",
      required: true,
      label_en: "How long have you had these symptoms?",
      label_hi: "आपको ये लक्षण कितने समय से हैं?",
      chips: [{ value: "1_3_days", en: "1-3 days", hi: "1-3 दिन" }],
    },
    {
      key: "known_allergies",
      section: "medical_history",
      type: "text_with_chips",
      required: false,
      label_en: "Do you have any medicine allergies?",
      label_hi: "क्या आपको किसी दवा से एलर्जी है?",
      chips: [{ value: "penicillin", en: "Penicillin", hi: "पेनिसिलिन" }],
    },
  ],
  department_questions: [
    {
      key: "gen_med_symptoms",
      section: "department_specific",
      type: "multi_choice_with_text",
      label_en: "Select any symptoms you are experiencing:",
      label_hi: "कृपया अपने वर्तमान लक्षण चुनें:",
      chips: [{ value: "fever", en: "Fever", hi: "बुखार" }],
    },
    {
      key: "gen_med_fever_temp",
      section: "department_specific",
      type: "text",
      conditional_on: { question_key: "gen_med_symptoms", includes: "fever" },
      label_en: "If you measured your fever, what was the highest reading?",
      label_hi: "यदि आपने बुखार नापा है, तो अधिकतम तापमान कितना था?",
    },
  ],
  review_of_systems: [
    {
      key: "ros_respiratory",
      section: "review_of_systems",
      system: "respiratory",
      label_en: "Respiratory (shortness of breath, cough)",
      label_hi: "श्वसन तंत्र (सांस फूलना, खांसी)",
    },
  ],
};

describe("Phase 4 Bilingual Patient Kiosk & Intake Workflows", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("switches UI text cleanly between English and Hindi dictionaries", async () => {
    vi.spyOn(apiClient, "get").mockRejectedValue(new Error("unauthenticated"));

    renderAppAt(["/checkin"]);

    expect(await screen.findByText("Patient OPD Kiosk Check-In")).toBeInTheDocument();

    fireEvent.click(screen.getAllByRole("button", { name: "हिन्दी" })[0]);
    expect(await screen.findByText("मरीज ओपीडी कियोस्क चेक-इन")).toBeInTheDocument();
  });

  it("validates empty visit code and redeems valid code into consent and conditional interview", async () => {
    let consentAccepted = false;
    vi.spyOn(apiClient, "get").mockImplementation(async (url: string) => {
      if (url === "/auth/me") {
        throw new Error("not logged in");
      }
      if (url === "/encounters/42/documents") {
        return { data: { success: true, message: "OK", data: [] } };
      }
      if (url === "/intake/encounters/42") {
        return {
          data: {
            success: true,
            message: "OK",
            data: {
              encounter_id: 42,
              encounter_code: "ENC-TEST-0042",
              token_display: "GM-001",
              status: "kiosk_in_progress",
              selected_language: "en",
              department_code: "GEN_MED",
              department_name: "General Medicine",
              department_name_hi: "सामान्य चिकित्सा",
              template_version_id: 1,
              template_schema: SAMPLE_TEMPLATE_SCHEMA,
              consent: consentAccepted
                ? {
                    id: 1,
                    encounter_id: 42,
                    consent_type: "opd_case_taking_and_documentation",
                    consent_version: "1.0",
                    language: "en",
                    accepted: true,
                    accepted_at: "2026-11-30T10:00:00Z",
                    withdrawn_at: null,
                  }
                : null,
              answers: [],
              emergency_notice: {
                has_active_warning: false,
                disclaimer_en: "",
                disclaimer_hi: "",
                warnings: [],
              },
              editable_by_patient: true,
              intake_started_at: "2026-11-30T10:00:00Z",
              intake_completed_at: null,
            },
          },
        };
      }
      if (url === "/intake/encounters/42/status") {
        return {
          data: {
            success: true,
            message: "OK",
            data: {
              encounter_id: 42,
              encounter_code: "ENC-TEST-0042",
              token_display: "GM-001",
              status: "intake_completed",
              department_name: "General Medicine",
              department_name_hi: "सामान्य चिकित्सा",
              room_number: "OPD-101",
              selected_language: "en",
              consent_accepted: true,
              answered_count: 5,
              intake_completed_at: "2026-11-30T10:05:00Z",
              has_emergency_warning: false,
              emergency_disclaimer_en: null,
              emergency_disclaimer_hi: null,
              last_updated_at: "2026-11-30T10:05:00Z",
            },
          },
        };
      }
      throw new Error(`Unexpected GET ${url}`);
    });

    vi.spyOn(apiClient, "post").mockImplementation(async (url: string) => {
      if (url === "/kiosk/redeem") {
        return {
          data: {
            success: true,
            message: "OK",
            data: {
              patient_token: "scoped-patient-jwt",
              token_type: "bearer",
              encounter_id: 42,
              encounter_code: "ENC-TEST-0042",
              token_display: "GM-001",
              department_code: "GEN_MED",
              department_name: "General Medicine",
              department_name_hi: "सामान्य चिकित्सा",
              selected_language: "en",
              kiosk_inactivity_timeout_seconds: 90,
              kiosk_warning_seconds: 15,
            },
          },
        };
      }
      if (url === "/intake/encounters/42/consent") {
        consentAccepted = true;
        return { data: { success: true, message: "OK", data: { accepted: true } } };
      }
      if (url === "/intake/encounters/42/submit") {
        return { data: { success: true, message: "OK", data: { status: "intake_completed" } } };
      }
      throw new Error(`Unexpected POST ${url}`);
    });

    vi.spyOn(apiClient, "put").mockResolvedValue({
      data: {
        success: true,
        message: "OK",
        data: {
          answers: [],
          emergency_notice: {
            has_active_warning: false,
            disclaimer_en: "",
            disclaimer_hi: "",
            warnings: [],
          },
        },
      },
    });

    renderAppAt(["/checkin"]);

    // Submitting empty form displays accessible alert
    fireEvent.click(screen.getByRole("button", { name: "Start Case-Taking Intake" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Please enter your visit code or QR token."
    );

    // Enter valid visit code -> navigates to Consent page
    fireEvent.change(screen.getByLabelText("Visit Check-In Code"), {
      target: { value: "ABCD-2345" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Start Case-Taking Intake" }));

    expect(await screen.findByText("Patient Consent for OPD Case-Taking")).toBeInTheDocument();

    // Accept consent -> Q1 Chief Complaint (clickable option + text + progress counter)
    fireEvent.click(screen.getByRole("button", { name: /I Agree/i }));
    expect(await screen.findByText("What is your main health concern today?")).toBeInTheDocument();
    expect(screen.getByText(/0 of 6 answered \(0%\)/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Fever & Chills" }));
    fireEvent.change(screen.getByLabelText(/What is your main health concern today/i), {
      target: { value: "High fever since two days" },
    });
    expect(screen.getByText(/1 of 6 answered/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Next Question/i }));

    // Q2 Onset
    expect(await screen.findByText("How did this problem start?")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Sudden" }));
    fireEvent.click(screen.getByRole("button", { name: /Previous/i }));
    expect(await screen.findByText("What is your main health concern today?")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Next Question/i }));
    fireEvent.click(await screen.findByRole("button", { name: /Next Question/i }));

    // Q3 Duration
    expect(await screen.findByText("How long have you had these symptoms?")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "1-3 days" }));
    fireEvent.click(screen.getByRole("button", { name: /Next Question/i }));

    // Q4 Department Questions -> Verify conditional follow-up question appears ONLY after Fever chip is selected
    expect(await screen.findByText("Select any symptoms you are experiencing:")).toBeInTheDocument();
    expect(screen.queryByText(/highest reading/i)).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Fever" }));
    fireEvent.click(screen.getByRole("button", { name: /Next Question/i }));
    expect(await screen.findByText(/highest reading/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Next Question/i }));

    // Q6 Medical History (Allergies)
    expect(await screen.findByText(/medicine allergies/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Next Question/i }));

    // Q7 Review of Systems
    expect(await screen.findByText(/Mark each body system accurately/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Reported Absent" }));
    fireEvent.click(screen.getByRole("button", { name: /Next: Medical Documents/i }));

    // Medical Documents (Optional) -> Review & Submit
    expect(await screen.findByText("Medical Documents & OCR Extraction")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Next: Review & Submit/i }));
    expect(await screen.findByRole("heading", { name: "Review & Submit" })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Submit to OPD Queue/i }));
    await waitFor(() => {
      expect(screen.getByText("Your OPD Check-In Status")).toBeInTheDocument();
    });
  });

  it("shows 15-second inactivity warning at 75s and clears screen at 90s", async () => {
    vi.useFakeTimers();

    vi.spyOn(apiClient, "get").mockImplementation(async (url: string) => {
      if (url === "/auth/me") {
        throw new Error("not logged in");
      }
      if (url === "/encounters/42/documents") {
        return { data: { success: true, message: "OK", data: [] } };
      }
      if (url === "/intake/encounters/42") {
        return {
          data: {
            success: true,
            message: "OK",
            data: {
              encounter_id: 42,
              encounter_code: "ENC-TEST-0042",
              token_display: "GM-001",
              status: "kiosk_in_progress",
              selected_language: "en",
              department_code: "GEN_MED",
              department_name: "General Medicine",
              department_name_hi: "सामान्य चिकित्सा",
              template_version_id: 1,
              template_schema: SAMPLE_TEMPLATE_SCHEMA,
              consent: null,
              answers: [],
              emergency_notice: {
                has_active_warning: false,
                disclaimer_en: "",
                disclaimer_hi: "",
                warnings: [],
              },
              editable_by_patient: true,
              intake_started_at: "2026-11-30T10:00:00Z",
              intake_completed_at: null,
            },
          },
        };
      }
      throw new Error(`Unexpected GET ${url}`);
    });

    renderAppAt(["/kiosk/intake/42"]);

    // Flush initial effect microtasks under fake timers
    await act(async () => {
      await vi.advanceTimersByTimeAsync(100);
    });
    expect(screen.getByText("Patient Consent for OPD Case-Taking")).toBeInTheDocument();

    // Advance 76 seconds -> warning dialog opens with 15s countdown
    await act(async () => {
      await vi.advanceTimersByTimeAsync(76_000);
    });
    expect(screen.getByRole("dialog")).toHaveTextContent("Kiosk Session Timeout Warning");

    // Advance past 90 seconds -> session clears and navigates back to /checkin
    await act(async () => {
      await vi.advanceTimersByTimeAsync(16_000);
    });
    expect(screen.getByText("Patient OPD Kiosk Check-In")).toBeInTheDocument();

    vi.useRealTimers();
  });
});
