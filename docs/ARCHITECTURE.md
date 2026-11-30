# MediCase System Architecture

## 1. High-Level Architecture

MediCase separates the frontend presentation & browser OCR client from a stateful FastAPI REST API backed by a relational SQLite/PostgreSQL schema managed by Alembic.

```text
+-----------------------------------+        HTTPS / Cookies + Bearer + CSRF        +--------------------------------------+
|  React 18 + Vite + Tailwind SPA   |  <----------------------------------------->  |       FastAPI Backend (/api/v1)      |
|                                   |                                               |                                      |
| - Patient Kiosk (/checkin, /kiosk)|                                               | - Auth (Argon2id, JWT, CSRF, RL)     |
| - Staff Desks (/reception, /nurse,|                                               | - Reception, Tokens, Appointments    |
|   /doctor, /analytics, /admin)    |                                               | - Bilingual Intake & Demo Rules      |
| - Public Queue (/queue-display)   |                                               | - Triage Vitals & Escalations        |
| - Client OCR (PDF.js+Tesseract.js)|                                               | - Private Storage & fpdf2 PDF Export |
+-----------------------------------+                                               | - Google Gen AI + Fallback Summary   |
                                                                                    +-------------------+------------------+
                                                                                                        | SQLAlchemy 2.x
                                                                                                        v
                                                                                    +--------------------------------------+
                                                                                    |     SQLite (dev) / PostgreSQL        |
                                                                                    |  29 Relational Tables via Alembic    |
                                                                                    +--------------------------------------+
```

## 2. Domain Scope & Design Principles

- **Conventional General-Hospital OPD Only**: Configured departments are General Medicine (`GEN_MED`), ENT (`ENT`), Orthopedics (`ORTHO`), Dermatology (`DERM`), and Pediatrics (`PEDS`). No Ayurvedic assessments (`Prakriti`, `Vikriti`, `Dosha`, `Agni`, `Koshta`) are present anywhere in schemas, templates, or UI.
- **Database Portability**: SQLAlchemy 2.x models and Alembic migrations (`backend/migrations/`) avoid SQLite-only SQL extensions outside dialect-branched token sequence upsert logic (`sqlite_insert` vs `pg_insert` in `app/services/reception.py`), enabling seamless transition to hosted PostgreSQL via `DATABASE_URL`.
- **Non-Public File Handling**: Uploaded PDFs and images reside under `UPLOAD_DIR` (`./storage/uploads` by default) and are streamed strictly after RBAC + patient-scope checks via `/api/v1/documents/{document_id}/content`.

## 3. Core Database Table Groups (`backend/app/models/`)

| Module | Tables | Purpose |
|---|---|---|
| `auth.py` | `roles`, `users`, `refresh_sessions`, `audit_events` | Staff accounts, RBAC roles, refresh token rotation families, security/clinical audit trail |
| `hospital.py` | `departments`, `doctor_profiles`, `doctor_schedules`, `app_settings` | General-hospital departments, OPD rooms, doctor schedules, configurable demo warning rules & queue config |
| `patient.py` | `patients`, `patient_duplicate_checks`, `appointments`, `encounters`, `opd_token_sequences`, `encounter_status_history` | Synthetic demographics (`uhid`), duplicate review logs, atomic token sequencing, encounter lifecycle |
| `kiosk.py` | `kiosk_devices`, `visit_checkin_codes` | Registered kiosk device tokens (hashed) and expiring single-use visit check-in codes (hashed) |
| `intake.py` | `intake_templates`, `intake_template_versions`, `patient_consents`, `interview_answers` | Versioned bilingual templates, explicit consent audit, patient-reported intake answers & uncertainty states |
| `clinical.py` | `allergen_catalog`, `medicine_ingredient_mappings`, `allergies`, `encounter_vitals`, `red_flag_events`, `encounter_ai_drafts`, `clinical_notes`, `prescriptions` | Allergies, staff-recorded vitals, demo red-flag acknowledgements/overrides, provenance-tagged AI/demo drafts, signed notes, and prescriptions |
| `document.py` | `medical_documents`, `document_extractions` | Uploaded document metadata, SHA-256 checksums, page counts, raw OCR text, and manual corrections |

## 4. Dual Authentication Contexts

1. **Staff Accounts**: Signed short-lived JWT access token in memory (`Authorization: Bearer ...`) paired with HttpOnly refresh cookies (`medicase_refresh`) supporting rotation + reuse family revocation, plus `X-CSRF-Token` double-submit validation (`medicase_csrf`).
2. **Patient Kiosk Sessions**: Expiring single-use visit code (`MC-XXXX-XXXX` or signed QR token) redeemed once at `POST /api/v1/kiosk/redeem` in exchange for a scoped `patient` bearer token bound exclusively to `encounter_id` and `patient_id`.
3. **Kiosk Devices**: Optional hardware kiosk header (`X-Kiosk-Token`) hashed in `kiosk_devices`, assignable and revocable by admins.

## 5. Bilingual PDF Shaping Pipeline

`backend/app/services/pdf_export.py` generates bilingual English + Devanagari Hindi encounter PDFs using `fpdf2==2.9.0` with HarfBuzz (`uharfbuzz==0.57.0`) text shaping and bundled static Noto Sans / Noto Sans Devanagari fonts in `backend/app/assets/fonts/`. Every exported document marks unsigned consultations prominently as `UNREVIEWED DRAFT — NOT A FINAL CLINICAL RECORD`.
