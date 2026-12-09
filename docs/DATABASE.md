# MediCare Integrated — Database Schema Documentation

## 1. Entity Relationship Diagram

```mermaid
erDiagram
    USERS ||--o| PATIENT_PROFILES : "patient role"
    USERS ||--o| DOCTOR_PROFILES : "doctor role"
    SPECIALTIES ||--o{ DOCTOR_PROFILES : "categorizes"
    DOCTOR_PROFILES ||--o{ AVAILABILITY_RULES : "defines windows"
    PATIENT_PROFILES ||--o{ APPOINTMENTS : "books"
    DOCTOR_PROFILES ||--o{ APPOINTMENTS : "assigned to"
    APPOINTMENTS ||--o{ KIOSK_VISIT_CODES : "mints single-use slip"
    APPOINTMENTS ||--o| ENCOUNTERS : "links clinical intake"
    APPOINTMENTS ||--o| PRESCRIPTIONS : "produces Rx"
    PRESCRIPTIONS ||--o{ PRESCRIPTION_ITEMS : "contains meds"
    ENCOUNTERS ||--o{ INTERVIEW_ANSWERS : "collects"
    ENCOUNTERS ||--o{ MEDICAL_DOCUMENTS : "stores"
    ENCOUNTERS ||--o| CLINICAL_SUMMARIES : "generates"
    ENCOUNTERS ||--o{ AUDIT_EVENTS : "records"
    MEDICAL_DOCUMENTS ||--o{ DOCUMENT_EXTRACTIONS : "OCR extracts"
    CLINICAL_SUMMARIES ||--o{ SUMMARY_REVISIONS : "tracks versions"

    USERS {
        int id PK
        string email UK
        string password_hash
        string full_name
        string role
        boolean is_active
        boolean must_change_password
        int created_by_id FK
        datetime created_at
    }

    DOCTOR_PROFILES {
        int id PK
        int user_id FK
        int specialty_id FK
        string qualification
        string license_number
        float fees
        string room_number
        boolean is_approved
    }

    APPOINTMENTS {
        int id PK
        string appointment_ref UK
        int patient_id FK
        int doctor_id FK
        string booking_channel
        date date
        time start_time
        time end_time
        string status
        string intake_status
        string token_number
    }

    KIOSK_VISIT_CODES {
        int id PK
        int appointment_id FK
        string code_hash UK
        string code_hint
        datetime expires_at
        datetime redeemed_at
        boolean is_revoked
    }

    PRESCRIPTIONS {
        int id PK
        int appointment_id FK
        int doctor_id FK
        int patient_id FK
        string prescription_number UK
        string status
        text diagnosis
        date follow_up_date
        datetime issued_at
    }
```

---

## 2. Integrity Constraints & Concurrency Controls

- **Double-Booking Prevention Index (`appointments`):**
  `uq_active_doctor_appointment_slot` is a partial unique index on `(doctor_id, date, start_time)` with `WHERE status != 'cancelled'`. Cancelling a confirmed slot immediately frees it for other patients without losing audit history.
- **SQLite Foreign Keys:** `PRAGMA foreign_keys=ON` executes on every new SQLite DB connection in `backend/app/db/database.py`.
- **Single-Use Kiosk Codes (`kiosk_visit_codes`):** Only SHA-256 hashes (`code_hash`) and masked hints (`MK-****-XXXX`) persist; raw secret codes are never stored at rest.
- **Immutable Prescriptions (`prescriptions`):** Enforce a unique 1:1 relationship with `appointment_id` and transition strictly `draft -> issued` (`issued_at` timestamped). Any write attempt after `status = 'issued'` raises `409 Conflict`.
- **Catalog-Only Production Seeding:** `backend/app/db/seed.py --catalogs-only` populates only clinical specialties when `ENVIRONMENT=production`.
