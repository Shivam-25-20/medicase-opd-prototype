# MediCase REST API Reference

Base URL (local development): `http://localhost:8000`
All JSON responses share a standard envelope:
```json
{
  "success": true,
  "message": "...",
  "data": { ... },
  "meta": {
    "timestamp": "2026-11-30T12:00:00Z",
    "academic_prototype": true
  }
}
```

## Health, Catalogs & Public Endpoints

| Method | Path | Auth Required | Description |
|---|---|---|---|
| `GET` | `/health` & `/api/v1/health` | Public | API & database connectivity + AI mode status |
| `GET` | `/api/v1/departments` | Public | Active general-hospital OPD departments |
| `GET` | `/api/v1/departments/{code}/template` | Public | Published bilingual intake template schema |
| `GET` | `/api/v1/doctors` | Public | OPD doctor summaries & room numbers |
| `GET` | `/api/v1/integrations/status` | Public | Honest status of unimplemented external integrations |
| `GET` | `/api/v1/public/queue-display` | Public | PII-free waiting/called OPD token display |

## Authentication (`/api/v1/auth`)

| Method | Path | Auth Required | Description |
|---|---|---|---|
| `POST` | `/api/v1/auth/login` | Public (Rate-limited) | Verify credentials, issue JWT access token + HttpOnly refresh cookie + CSRF cookie |
| `POST` | `/api/v1/auth/refresh` | Refresh cookie + CSRF | Rotate refresh token (revokes family on token reuse) |
| `POST` | `/api/v1/auth/logout` | Cookie + CSRF | Revoke active refresh session & clear cookies |
| `POST` | `/api/v1/auth/revoke-all-sessions` | Staff Bearer + CSRF | Revoke all active refresh sessions for actor or target user (admin) |
| `GET` | `/api/v1/auth/me` | Staff Bearer | Current authenticated staff user & doctor profile |

## Patients, Reception & Appointments

| Method | Path | Roles | Description |
|---|---|---|---|
| `POST` | `/api/v1/patients/duplicate-check` | `receptionist`, `admin` | Multi-signal fuzzy/phone/DOB duplicate evaluation |
| `GET` | `/api/v1/patients` | Staff roles | Search synthetic patients by UHID, name, or phone |
| `GET` | `/api/v1/patients/{patient_id}` | Staff roles | Fetch single synthetic patient record |
| `POST` | `/api/v1/patients` | `receptionist`, `admin` | Register new synthetic patient (`MC-SYN-YYYY-NNNN`) |
| `PATCH` | `/api/v1/patients/{patient_id}` | `receptionist`, `admin` | Update patient demographics |
| `GET` | `/api/v1/appointments` | Staff roles | List OPD appointments filtered by date/dept/doctor/status |
| `POST` | `/api/v1/appointments` | `receptionist`, `admin` | Book appointment with atomic slot overlap check |
| `POST` | `/api/v1/appointments/{id}/confirm` | `receptionist`, `admin` | Confirm scheduled appointment |
| `POST` | `/api/v1/appointments/{id}/cancel` | `receptionist`, `admin` | Cancel scheduled/confirmed appointment |
| `POST` | `/api/v1/appointments/{id}/check-in` | `receptionist`, `admin` | Convert appointment into active encounter + atomic OPD token + visit code |
| `POST` | `/api/v1/encounters/walk-in` | `receptionist`, `admin` | Register walk-in encounter + atomic OPD token + visit code |
| `GET` | `/api/v1/encounters` | Staff roles | List OPD encounters |
| `GET` | `/api/v1/encounters/{id}/token-slip` | `receptionist`, `admin` | Printable token slip metadata |
| `POST` | `/api/v1/encounters/{id}/visit-code` | `receptionist`, `admin` | Re-issue new single-use visit code (revoking previous) |
| `POST` | `/api/v1/visit-codes/{code_id}/revoke` | `receptionist`, `admin` | Explicitly revoke visit code |

## Patient Kiosk & Bilingual Intake

| Method | Path | Auth / Role | Description |
|---|---|---|---|
| `POST` | `/api/v1/kiosk/redeem` | Public / Optional `X-Kiosk-Token` | Atomically redeem single-use visit code into patient-scoped encounter JWT |
| `POST` | `/api/v1/kiosk/staff-unlock` | `receptionist`, `triage_nurse`, `doctor`, `admin` | Verify staff PIN for kiosk unlock |
| `GET` | `/api/v1/intake/encounters/{id}` | `patient` (own encounter), Staff | Retrieve intake schema, answers, consent, and emergency notice |
| `PATCH` | `/api/v1/intake/encounters/{id}/language` | `patient` (own encounter), Staff | Switch `en` / `hi` interview language |
| `POST` | `/api/v1/intake/encounters/{id}/consent` | `patient` (own encounter), `receptionist`, `admin` | Record bilingual digital intake consent |
| `POST` | `/api/v1/intake/encounters/{id}/consent/withdraw` | `patient` (own encounter), `receptionist`, `admin` | Record consent withdrawal |
| `PUT` | `/api/v1/intake/encounters/{id}/answers` | `patient` (own encounter), `triage_nurse`, `doctor` | Save/update answers preserving wording, uncertainty states & allergies |
| `POST` | `/api/v1/intake/encounters/{id}/submit` | `patient` (own encounter), `receptionist`, `admin` | Validate required fields & submit intake into triage queue |
| `GET` | `/api/v1/intake/encounters/{id}/status` | `patient` (own encounter), Staff | Encounter progress & token status |

## Nurse Triage, Medical Documents & OCR

| Method | Path | Roles | Description |
|---|---|---|---|
| `GET` | `/api/v1/triage/queue` | `triage_nurse`, `doctor`, `admin` | Triage queue ordered by escalation priority and arrival |
| `GET` | `/api/v1/triage/encounters/{id}` | `triage_nurse`, `doctor`, `admin` | Detailed intake, vitals, and demo risk indicators |
| `POST` | `/api/v1/triage/encounters/{id}/vitals` | `triage_nurse`, `doctor` | Record vital measurements and evaluate deterministic warning rules |
| `POST` | `/api/v1/triage/red-flags/{event_id}/resolve` | `triage_nurse`, `doctor` | Acknowledge, escalate, or override (reason required) warning events |
| `GET` | `/api/v1/documents/limits` | `patient`, `triage_nurse`, `doctor`, `admin` | Upload size, MIME types, and max PDF page constraints |
| `POST` | `/api/v1/encounters/{id}/documents` | `patient` (own + consented), `triage_nurse`, `doctor`, `admin` | Upload PDF/JPEG/PNG to private storage |
| `GET` | `/api/v1/encounters/{id}/documents` | `patient` (own), `triage_nurse`, `doctor`, `admin` | List encounter documents & OCR extraction status |
| `GET` | `/api/v1/patients/{patient_id}/documents` | `triage_nurse`, `doctor`, `admin` | Patient chronological document archive |
| `GET` | `/api/v1/documents/{doc_id}/content` | `patient` (own), `triage_nurse`, `doctor`, `admin` | Stream private file with `nosniff` security headers |
| `PUT` | `/api/v1/documents/{doc_id}/ocr` | `patient` (own), `triage_nurse`, `doctor`, `admin` | Save raw OCR output or corrected text preserving OCR provenance |

## Doctor Consultation, AI/Demo Summary, Prescriptions & PDF Export

| Method | Path | Roles | Description |
|---|---|---|---|
| `GET` | `/api/v1/doctor/queue` | `doctor`, `admin` | Doctor consultation queue ordered by escalation and token order |
| `POST` | `/api/v1/doctor/queue/call-next` | `doctor` | Call next waiting patient in queue |
| `POST` | `/api/v1/doctor/encounters/{id}/call` | `doctor` | Call specific patient token |
| `POST` | `/api/v1/doctor/encounters/{id}/recall` | `doctor` | Re-announce patient token |
| `POST` | `/api/v1/doctor/encounters/{id}/no-show` | `doctor` | Mark encounter as no-show |
| `POST` | `/api/v1/doctor/encounters/{id}/transfer` | `doctor`, `admin` | Transfer encounter to another department with audit history |
| `GET` | `/api/v1/doctor/encounters/{id}` | `doctor`, `admin` | Unified consultation workspace payload |
| `GET` | `/api/v1/doctor/encounters/{id}/follow-up-comparison` | `doctor`, `admin` | Compare current vs prior encounter vitals |
| `POST` | `/api/v1/doctor/encounters/{id}/ai-draft` | `doctor`, `admin` | Generate Gemini summary draft or deterministic demo fallback |
| `PATCH` | `/api/v1/doctor/ai-drafts/{draft_id}` | `doctor` | Save doctor edits to draft without mutating source intake answers |
| `POST` | `/api/v1/doctor/encounters/{id}/notes` | `doctor` | Save draft clinical note |
| `PUT` | `/api/v1/doctor/encounters/{id}/notes/{note_id}` | `doctor` | Update unsigned clinical note |
| `POST` | `/api/v1/doctor/encounters/{id}/notes/{note_id}/sign` | `doctor` | Sign & lock clinical note |
| `POST` | `/api/v1/doctor/encounters/{id}/notes/{note_id}/amend` | `doctor` | Record versioned post-signature amendment |
| `POST` | `/api/v1/doctor/encounters/{id}/prescriptions/allergy-check` | `doctor` | Cross-check planned medicines against active patient allergies |
| `POST` | `/api/v1/doctor/encounters/{id}/prescriptions` | `doctor` | Save prescription draft |
| `POST` | `/api/v1/doctor/prescriptions/{rx_id}/sign` | `doctor` | Sign prescription (blocks unacknowledged allergy conflicts) |
| `GET` | `/api/v1/doctor/encounters/{id}/export-pdf` | `doctor`, `admin` | Download bilingual English/Devanagari encounter summary PDF |

## Administration & Analytics

| Method | Path | Roles | Description |
|---|---|---|---|
| `GET` | `/api/v1/analytics/overview` | `admin`, `doctor` | Real database OPD metrics filtered by date & department |
| `GET` / `POST` / `PATCH` | `/api/v1/admin/users` | `admin` | Manage hospital staff accounts |
| `POST` | `/api/v1/admin/doctors`, `PUT /admin/doctors/{id}/schedule` | `admin` | Manage doctor profiles & schedules |
| `POST` / `PATCH` | `/api/v1/admin/departments` | `admin` | Manage general-hospital OPD departments |
| `GET` / `POST` | `/api/v1/admin/kiosks`, `.../rotate-token`, `.../revoke` | `admin` | Manage kiosk device credentials |
| `GET` / `POST` | `/api/v1/admin/templates`, `.../versions` | `admin` | View & publish bilingual intake template versions |
| `GET` / `PUT` | `/api/v1/admin/rules/vital-warnings` | `admin` | View & configure demonstration vital warning rules |
| `GET` | `/api/v1/admin/audit-events` | `admin` | Inspect security & clinical audit events |
