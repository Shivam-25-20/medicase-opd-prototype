import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { getDictionary, type TranslationDictionary } from "../i18n";
import { apiClient, setPatientKioskToken, setStaffAuthTokens } from "../services/api";
import type { ApiEnvelope, AuthUser, KioskRedeemResponse, LanguageCode } from "../types/api";

interface AppContextValue {
  language: LanguageCode;
  setLanguage: (lang: LanguageCode) => void;
  t: TranslationDictionary;
  staffUser: AuthUser | null;
  authLoading: boolean;
  setStaffSession: (user: AuthUser | null, accessToken?: string | null, csrfToken?: string | null) => void;
  logoutStaff: () => Promise<void>;
  kioskSession: KioskRedeemResponse | null;
  startKioskSession: (session: KioskRedeemResponse) => void;
  clearKioskSession: () => void;
}

const AppContext = createContext<AppContextValue | undefined>(undefined);

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [language, setLanguageState] = useState<LanguageCode>("en");
  const [staffUser, setStaffUser] = useState<AuthUser | null>(null);
  const [authLoading, setAuthLoading] = useState<boolean>(true);
  const [kioskSession, setKioskSession] = useState<KioskRedeemResponse | null>(null);

  const setLanguage = useCallback((lang: LanguageCode) => {
    setLanguageState(lang);
    document.documentElement.lang = lang;
  }, []);

  const setStaffSession = useCallback(
    (user: AuthUser | null, accessToken: string | null = null, csrfToken: string | null = null) => {
      setStaffUser(user);
      if (user === null) {
        setStaffAuthTokens(null, null);
      } else if (accessToken !== null || csrfToken !== null) {
        setStaffAuthTokens(accessToken, csrfToken);
      }
    },
    []
  );

  const logoutStaff = useCallback(async () => {
    try {
      await apiClient.post("/auth/logout");
    } catch {
      // Clear local session state even if server session already expired.
    } finally {
      setStaffUser(null);
      setStaffAuthTokens(null, null);
    }
  }, []);

  const startKioskSession = useCallback((session: KioskRedeemResponse) => {
    setPatientKioskToken(session.patient_token);
    setKioskSession(session);
    if (session.selected_language === "en" || session.selected_language === "hi") {
      setLanguageState(session.selected_language);
    }
  }, []);

  const clearKioskSession = useCallback(() => {
    setPatientKioskToken(null);
    setKioskSession(null);
  }, []);

  useEffect(() => {
    let active = true;
    async function hydrateStaffSession() {
      try {
        const res = await apiClient.get<ApiEnvelope<AuthUser>>("/auth/me");
        if (active && res.data?.data) {
          setStaffUser(res.data.data);
        }
      } catch {
        if (active) setStaffUser(null);
      } finally {
        if (active) setAuthLoading(false);
      }
    }
    void hydrateStaffSession();
    return () => {
      active = false;
    };
  }, []);

  const t = getDictionary(language);

  return (
    <AppContext.Provider
      value={{
        language,
        setLanguage,
        t,
        staffUser,
        authLoading,
        setStaffSession,
        logoutStaff,
        kioskSession,
        startKioskSession,
        clearKioskSession,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAppContext(): AppContextValue {
  const ctx = useContext(AppContext);
  if (!ctx) {
    throw new Error("useAppContext must be used inside AppProvider");
  }
  return ctx;
}
