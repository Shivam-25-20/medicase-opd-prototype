import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { ErrorBoundary } from "../components/ErrorBoundary";
import { AppProvider } from "../context/AppContext";
import { apiClient, setPatientKioskToken, setStaffAuthTokens } from "../services/api";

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

describe("Phase 9 End-to-End Routing, Error Boundaries, Kiosk Doc Token & Admin Console", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    setStaffAuthTokens(null, null);
    setPatientKioskToken(null);
    window.history.replaceState({}, "", "/");
  });

  it("renders ErrorBoundary recovery screen when a child throws", () => {
    const consoleErr = vi.spyOn(console, "error").mockImplementation(() => {});
    function BrokenChild(): JSX.Element {
      throw new Error("Simulated component crash");
    }

    render(
      <ErrorBoundary>
        <BrokenChild />
      </ErrorBoundary>
    );

    expect(screen.getByText("Something went wrong")).toBeInTheDocument();
    expect(screen.getByText("Simulated component crash")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Return Home" })).toBeInTheDocument();
    consoleErr.mockRestore();
  });

  it("enforces role guards for unauthorized roles and renders NotFound fallback", async () => {
    vi.spyOn(apiClient, "get").mockImplementation(async (url: string) => {
      if (url === "/auth/me") {
        return {
          data: {
            success: true,
            message: "OK",
            data: {
              id: 3,
              username: "nurse.demo",
              email: "nurse@medicase.example",
              full_name: "Triage Nurse",
              role: "triage_nurse",
              is_active: true,
              last_login_at: null,
              doctor_profile: null,
            },
          },
        };
      }
      throw new Error(`Unexpected GET ${url}`);
    });

    renderApp(["/admin"]);
    expect(await screen.findByText("Access Restricted")).toBeInTheDocument();

    renderApp(["/nonexistent-route"]);
    expect(await screen.findByText("Page Not Found")).toBeInTheDocument();
  });

  it("attaches patient kiosk token on kiosk document requests and staff token on staff routes", async () => {
    setStaffAuthTokens("staff-jwt-token", "csrf-123");
    setPatientKioskToken("patient-kiosk-token");

    window.history.replaceState({}, "", "/kiosk/intake/42");
    const adapter = vi.fn().mockResolvedValue({
      data: { success: true, data: [] },
      status: 200,
      statusText: "OK",
      headers: {},
      config: {},
    });

    await apiClient.get("/encounters/42/documents", { adapter });
    expect(adapter.mock.calls[0][0].headers.Authorization).toBe("Bearer patient-kiosk-token");

    window.history.replaceState({}, "", "/doctor");
    await apiClient.get("/encounters/42/documents", { adapter });
    expect(adapter.mock.calls[1][0].headers.Authorization).toBe("Bearer staff-jwt-token");
  });

  it("supports admin kiosk registration and bilingual template versioning in Admin Console", async () => {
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
      if (url === "/departments") {
        return {
          data: {
            success: true,
            message: "OK",
            data: [{ id: 1, code: "GEN_MED", name: "General Medicine", name_hi: "सामान्य चिकित्सा", room_number: "OPD-101", is_active: true }],
          },
        };
      }
      if (url === "/admin/users") {
        return { data: { success: true, message: "OK", data: [] } };
      }
      if (url === "/admin/kiosks") {
        return { data: { success: true, message: "OK", data: [] } };
      }
      if (url === "/admin/audit-events") {
        return { data: { success: true, message: "OK", data: [] } };
      }
      if (url === "/admin/templates") {
        return {
          data: {
            success: true,
            message: "OK",
            data: [
              {
                id: 1,
                department_id: 1,
                code: "GEN_MED_INTAKE",
                name: "General Medicine Intake",
                name_hi: "सामान्य चिकित्सा प्रश्नावली",
                is_active: true,
                latest_version: {
                  id: 1,
                  version_number: 1,
                  schema_json: { department_code: "GEN_MED", common_questions: [] },
                  is_published: true,
                  created_at: "2026-11-30T08:00:00Z",
                },
              },
            ],
          },
        };
      }
      throw new Error(`Unexpected GET ${url}`);
    });

    const postSpy = vi.spyOn(apiClient, "post").mockImplementation(async (url: string) => {
      if (url === "/admin/templates/1/versions") {
        return {
          data: {
            success: true,
            message: "Created",
            data: { id: 2, version_number: 2, schema_json: {}, is_published: true, created_at: "2026-11-30T09:00:00Z" },
          },
        };
      }
      throw new Error(`Unexpected POST ${url}`);
    });

    renderApp(["/admin"]);

    expect(await screen.findByText("Hospital Administration Console")).toBeInTheDocument();
    const templatesTab = await screen.findByRole("button", { name: /Intake Templates \(1\)/i });
    fireEvent.click(templatesTab);

    expect(await screen.findByText("Department Bilingual Intake Templates")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Publish New Template Version/i }));

    await waitFor(() => {
      expect(postSpy).toHaveBeenCalledWith(
        "/admin/templates/1/versions",
        expect.objectContaining({ is_published: true })
      );
    });
    expect(await screen.findByText(/Published new bilingual intake template version/i)).toBeInTheDocument();
  });
});
