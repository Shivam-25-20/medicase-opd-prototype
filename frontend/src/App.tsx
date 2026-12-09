import React, { lazy, Suspense } from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { LanguageProvider } from './hooks/useLanguage';
import { AuthProvider } from './hooks/useAuth';
import { ProtectedRoute } from './components/auth/ProtectedRoute';
import { MainLayout } from './layouts/MainLayout';
import { KioskLayout } from './layouts/KioskLayout';
import { LandingPage } from './pages/LandingPage';
import { LoginPage } from './pages/LoginPage';
import { RegisterPatientPage } from './pages/RegisterPatientPage';
import { RegisterDoctorPage } from './pages/RegisterDoctorPage';
import { UnauthorizedPage } from './pages/UnauthorizedPage';
import { PatientRegistrationPage } from './pages/PatientRegistrationPage';
import { KioskCheckInCodePage } from './pages/KioskCheckInCodePage';
import { PatientCheckInPage } from './pages/PatientCheckInPage';
import { GuidedInterviewPage } from './pages/GuidedInterviewPage';
import { SummaryPreviewPage } from './pages/SummaryPreviewPage';
import { SettingsIntegrationPage } from './pages/SettingsIntegrationPage';
import { NotFoundPage } from './pages/NotFoundPage';

const PatientPortalPage = lazy(() =>
  import('./pages/PatientPortalPage').then((m) => ({ default: m.PatientPortalPage }))
);
const ReceptionDashboardPage = lazy(() =>
  import('./pages/ReceptionDashboardPage').then((m) => ({ default: m.ReceptionDashboardPage }))
);
const AdminDashboardPage = lazy(() =>
  import('./pages/AdminDashboardPage').then((m) => ({ default: m.AdminDashboardPage }))
);
const DocumentUploadPage = lazy(() =>
  import('./pages/DocumentUploadPage').then((m) => ({ default: m.DocumentUploadPage }))
);
const DoctorDashboardPage = lazy(() =>
  import('./pages/DoctorDashboardPage').then((m) => ({ default: m.DoctorDashboardPage }))
);
const EncounterDetailPage = lazy(() =>
  import('./pages/EncounterDetailPage').then((m) => ({ default: m.EncounterDetailPage }))
);
const PrescriptionViewPage = lazy(() =>
  import('./pages/PrescriptionViewPage').then((m) => ({ default: m.PrescriptionViewPage }))
);
const AnalyticsDashboardPage = lazy(() =>
  import('./pages/AnalyticsDashboardPage').then((m) => ({ default: m.AnalyticsDashboardPage }))
);
const QueueBoardPage = lazy(() =>
  import('./pages/QueueBoardPage').then((m) => ({ default: m.QueueBoardPage }))
);

const RouteFallback: React.FC = () => (
  <div className="py-16 text-center text-xs font-semibold text-slate-500">
    Loading portal module...
  </div>
);

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
});

export const App: React.FC = () => {
  return (
    <QueryClientProvider client={queryClient}>
      <LanguageProvider>
        <AuthProvider>
          <BrowserRouter>
            <Suspense fallback={<RouteFallback />}>
              <Routes>
              {/* Standard Portal Layout Routes */}
              <Route element={<MainLayout />}>
                <Route path="/" element={<LandingPage />} />
                <Route path="/login" element={<LoginPage />} />
                <Route path="/register/patient" element={<RegisterPatientPage />} />
                <Route path="/register/doctor" element={<RegisterDoctorPage />} />
                <Route path="/unauthorized" element={<UnauthorizedPage />} />
                <Route path="/queue-display" element={<QueueBoardPage />} />
                <Route path="/settings/integrations" element={<SettingsIntegrationPage />} />

                {/* Patient Role Portal */}
                <Route
                  path="/patient"
                  element={
                    <ProtectedRoute allowedRoles={['patient']}>
                      <PatientPortalPage />
                    </ProtectedRoute>
                  }
                />

                {/* Reception Desk Portal */}
                <Route
                  path="/reception"
                  element={
                    <ProtectedRoute allowedRoles={['reception', 'superadmin']}>
                      <ReceptionDashboardPage />
                    </ProtectedRoute>
                  }
                />

                {/* Doctor Portal */}
                <Route
                  path="/doctor"
                  element={
                    <ProtectedRoute allowedRoles={['doctor', 'superadmin']}>
                      <DoctorDashboardPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/doctor/encounters/:encounterId"
                  element={
                    <ProtectedRoute allowedRoles={['doctor', 'superadmin']}>
                      <EncounterDetailPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/analytics"
                  element={
                    <ProtectedRoute allowedRoles={['doctor', 'superadmin']}>
                      <AnalyticsDashboardPage />
                    </ProtectedRoute>
                  }
                />

                {/* SuperAdmin Portal */}
                <Route
                  path="/admin"
                  element={
                    <ProtectedRoute allowedRoles={['superadmin']}>
                      <AdminDashboardPage />
                    </ProtectedRoute>
                  }
                />

                {/* Digital Prescription Printable View (Issued Prescriptions & Doctor Drafts) */}
                <Route
                  path="/prescriptions/:prescriptionId"
                  element={
                    <ProtectedRoute allowedRoles={['patient', 'doctor', 'reception', 'superadmin']}>
                      <PrescriptionViewPage />
                    </ProtectedRoute>
                  }
                />

                <Route path="*" element={<NotFoundPage />} />
              </Route>

              {/* Specialized Patient Kiosk Layout Routes */}
              <Route element={<KioskLayout />}>
                <Route path="/kiosk" element={<KioskCheckInCodePage />} />
                <Route path="/kiosk/machine" element={<KioskCheckInCodePage />} />
                <Route path="/kiosk/register" element={<PatientRegistrationPage />} />
                <Route path="/kiosk/check-in/:encounterId" element={<PatientCheckInPage />} />
                <Route path="/kiosk/interview/:encounterId" element={<GuidedInterviewPage />} />
                <Route path="/kiosk/documents/:encounterId" element={<DocumentUploadPage />} />
                <Route path="/kiosk/summary/:encounterId" element={<SummaryPreviewPage />} />
              </Route>
            </Routes>
            </Suspense>
          </BrowserRouter>
        </AuthProvider>
      </LanguageProvider>
    </QueryClientProvider>
  );
};

export default App;
