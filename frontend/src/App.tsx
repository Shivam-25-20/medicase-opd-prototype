import { Navigate, Route, Routes } from "react-router-dom";
import { useAppContext } from "./context/AppContext";
import { PublicLayout } from "./layouts/PublicLayout";
import { StaffLayout } from "./layouts/StaffLayout";
import { KioskCheckInPage } from "./pages/KioskCheckInPage";
import { KioskIntakePage } from "./pages/KioskIntakePage";
import { KioskStatusPage } from "./pages/KioskStatusPage";
import { LandingPage } from "./pages/LandingPage";
import { LoginPage } from "./pages/LoginPage";
import { NotFoundPage } from "./pages/NotFoundPage";
import { AdminConsolePage } from "./pages/AdminConsolePage";
import { AnalyticsDashboardPage } from "./pages/AnalyticsDashboardPage";
import { DoctorDashboardPage } from "./pages/DoctorDashboardPage";
import { IntegrationStatusPage } from "./pages/IntegrationStatusPage";
import { NurseDashboardPage } from "./pages/NurseDashboardPage";
import { PublicQueueDisplayPage } from "./pages/PublicQueueDisplayPage";
import { ReceptionPage } from "./pages/ReceptionPage";
import { UnauthorizedPage } from "./pages/UnauthorizedPage";
import type { StaffRole } from "./types/api";

function RequireStaffRole({
  allowedRoles,
  children,
}: {
  allowedRoles: StaffRole[];
  children: React.ReactNode;
}) {
  const { staffUser, authLoading } = useAppContext();

  if (authLoading) {
    return <div className="p-8 text-center text-sm text-slate-600">Verifying session...</div>;
  }
  if (!staffUser) {
    return <Navigate to="/login" replace />;
  }
  if (!allowedRoles.includes(staffUser.role)) {
    return <Navigate to="/unauthorized" replace />;
  }
  return <>{children}</>;
}

export function App() {
  return (
    <Routes>
      <Route element={<PublicLayout />}>
        <Route path="/" element={<LandingPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/checkin" element={<KioskCheckInPage />} />
        <Route path="/queue-display" element={<PublicQueueDisplayPage />} />
        <Route path="/integrations" element={<IntegrationStatusPage />} />
        <Route path="/kiosk/intake/:encounterId" element={<KioskIntakePage />} />
        <Route path="/kiosk/status/:encounterId" element={<KioskStatusPage />} />
        <Route path="/unauthorized" element={<UnauthorizedPage />} />
      </Route>

      <Route
        element={
          <RequireStaffRole allowedRoles={["receptionist", "admin"]}>
            <StaffLayout />
          </RequireStaffRole>
        }
      >
        <Route path="/reception" element={<ReceptionPage />} />
      </Route>

      <Route
        element={
          <RequireStaffRole allowedRoles={["triage_nurse", "doctor", "admin"]}>
            <StaffLayout />
          </RequireStaffRole>
        }
      >
        <Route path="/nurse" element={<NurseDashboardPage />} />
      </Route>

      <Route
        element={
          <RequireStaffRole allowedRoles={["doctor", "admin"]}>
            <StaffLayout />
          </RequireStaffRole>
        }
      >
        <Route path="/doctor" element={<DoctorDashboardPage />} />
        <Route path="/analytics" element={<AnalyticsDashboardPage />} />
      </Route>

      <Route
        element={
          <RequireStaffRole allowedRoles={["admin"]}>
            <StaffLayout />
          </RequireStaffRole>
        }
      >
        <Route path="/admin" element={<AdminConsolePage />} />
      </Route>

      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}

export default App;
