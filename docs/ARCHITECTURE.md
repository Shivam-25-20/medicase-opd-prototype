# MediCare Integrated — System Architecture

## 1. End-to-End 4-Role & Dual-Intake Architecture

```mermaid
flowchart TD
    PatientOnline["Patient Portal (React /patient)"] -->|Book Slot| BookingAPI["FastAPI Slot & Appointment Service"]
    ReceptionDesk["Reception Desk (React /reception)"] -->|Walk-In Reg + Slot + Code| BookingAPI
    BookingAPI -->|Atomic Partial Unique Index| DB[("SQLite / Supabase PostgreSQL")]
    ReceptionDesk -->|Print Single-Use Slip MK-XXXX-XXXX| PatientWalkIn["Walk-In Patient"]

    PatientOnline -->|Start Pre-Visit Intake| EncounterEngine["Dual Intake & Consent Engine"]
    PatientWalkIn -->|Redeem MK Code on Lobby Kiosk /kiosk| KioskRedeem["Kiosk Token Redeemer (SHA-256 -> Scoped JWT)"]
    KioskRedeem --> EncounterEngine

    EncounterEngine -->|Grouped Bilingual Q&A + Web Speech| RedFlagEngine["Deterministic Red-Flag Rules"]
    EncounterEngine -->|Client-Side Tesseract.js OCR| DocUpload["Validated Upload Service"]
    RedFlagEngine --> DB
    DocUpload --> DB

    EncounterEngine -->|Encounter Complete + Active Consent| SummaryPipeline["Summary Generator"]
    SummaryPipeline -->|GEMINI_API_KEY configured| GeminiAPI["Google Gemini SDK (Backend Only)"]
    SummaryPipeline -->|No Key / Quota Exceeded| DemoFallback["Deterministic Offline Fallback"]
    GeminiAPI --> Delivery["Auto-Deliver Summary (intake_status = summary_ready)"]
    DemoFallback --> Delivery

    Delivery --> DoctorQueue["Doctor Consultation Queue (/doctor)"]
    DoctorQueue -->|Start Consult & Review Summary| ConsultWorkspace["Consultation Workspace (/doctor/encounters/:id)"]
    ConsultWorkspace -->|Compose & Permanently Issue| RxService["Immutable Rx + ReportLab PDF (/prescriptions/:id)"]
    RxService -->|Download / Print Official PDF| PatientRxPrint["Patient & Reception Print View"]
    SuperAdmin["SuperAdmin Portal (/admin)"] -->|Approve Doctors / Manage Staff / Analytics| DB
```

---

## 2. Layered Responsibility Separation

1. **Presentation Layer (`frontend/src/`):**
   - `layouts/MainLayout.tsx` & `layouts/KioskLayout.tsx`: Dedicated portal chrome vs full-touch lobby kiosk terminal chrome.
   - `hooks/useAuth.tsx`: Manages portal JWT state; `services/api.ts` persists scoped `kiosk_token` separately in `sessionStorage` so standalone kiosk sessions work safely without portal credentials.
   - `pages/` & `components/`: Zero direct DB/AI/PDF business logic in components; Pydantic-mirrored TypeScript types handle state transitions cleanly.
2. **API Gateway Layer (`backend/app/api/v1/`):**
   - Versioned `/api/v1` routers with `deps.py` role & bearer-scope enforcement (`require_patient`, `require_approved_doctor`, `require_reception`, `require_superadmin`, `get_kiosk_session`, `enforce_encounter_scope_if_present`).
3. **Domain Service & Rules Layer (`backend/app/services/`, `backend/app/rules/`):**
   - `appointment_service.py`, `reception_service.py`, `kiosk_service.py`, `consultation_service.py`, `prescription_service.py`, `prescription_pdf_service.py`, `summary_service.py`, `red_flags.py`.
4. **Persistence Layer (`backend/app/models/`, `backend/app/db/`):**
   - SQLAlchemy 2.x ORM with foreign keys enforced cleanly across SQLite (`PRAGMA foreign_keys=ON`) and PostgreSQL (`psycopg[binary]` with `prepare_threshold=None` for PgBouncer).
