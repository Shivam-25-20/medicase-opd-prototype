import axios, { type AxiosError } from "axios";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

let staffAccessToken: string | null = null;
let patientKioskToken: string | null = null;
let csrfMemoryToken: string | null = null;

export function setStaffAuthTokens(accessToken: string | null, csrfToken: string | null): void {
  staffAccessToken = accessToken;
  csrfMemoryToken = csrfToken;
}

export function setPatientKioskToken(token: string | null): void {
  patientKioskToken = token;
}

export function getPatientKioskToken(): string | null {
  return patientKioskToken;
}

function readCookie(name: string): string | null {
  const prefix = `${name}=`;
  const parts = document.cookie.split(";");
  for (const part of parts) {
    const trimmed = part.trim();
    if (trimmed.startsWith(prefix)) {
      return decodeURIComponent(trimmed.slice(prefix.length));
    }
  }
  return null;
}

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
  headers: {
    "Content-Type": "application/json",
  },
});

apiClient.interceptors.request.use((config) => {
  const url = config.url || "";
  const isOnKioskPage =
    typeof window !== "undefined" && window.location.pathname.startsWith("/kiosk");
  const isPatientScopedDocRoute =
    /^\/encounters\/\d+\/documents/.test(url) || /^\/documents(\/|$)/.test(url);
  const isKioskIntakeRoute =
    url.startsWith("/intake/") ||
    url.startsWith("/kiosk/redeem") ||
    (isOnKioskPage && isPatientScopedDocRoute) ||
    (!staffAccessToken && Boolean(patientKioskToken) && isPatientScopedDocRoute);

  if (isKioskIntakeRoute && patientKioskToken) {
    config.headers.Authorization = `Bearer ${patientKioskToken}`;
  } else if (staffAccessToken) {
    config.headers.Authorization = `Bearer ${staffAccessToken}`;
  }

  const method = (config.method || "get").toUpperCase();
  if (["POST", "PUT", "PATCH", "DELETE"].includes(method)) {
    const csrf = readCookie("medicase_csrf") || csrfMemoryToken;
    if (csrf) {
      config.headers["X-CSRF-Token"] = csrf;
    }
  }
  return config;
});

export function extractApiErrorMessage(err: unknown, fallback = "Request failed. Please try again."): string {
  if (axios.isAxiosError(err)) {
    const axiosErr = err as AxiosError<{ error?: { message?: string }; detail?: string }>;
    return (
      axiosErr.response?.data?.error?.message ||
      axiosErr.response?.data?.detail ||
      axiosErr.message ||
      fallback
    );
  }
  if (err instanceof Error) {
    return err.message;
  }
  return fallback;
}
