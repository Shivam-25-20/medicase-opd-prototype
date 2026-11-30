# MediCase Security, Privacy & Clinical Safety Architecture

## 1. Clinical Safety & Non-Diagnostic Guardrails

1. **No Automated Diagnosis or Prescribing**:
   - System prompts and Pydantic validation schemas (`backend/app/services/ai_summary.py`) restrict summary drafts exclusively to factual organization of provided inputs.
   - Prescriptions can only be authored and signed by authenticated `doctor` users and are blocked unless active allergy conflicts or unmapped manual warnings are explicitly acknowledged.
2. **Non-Fabrication of Missing Information**:
   - Intake answers distinguish `reported_present`, `reported_absent`, `not_asked`, `not_provided`, and `unable_to_answer`. Unanswered systems or skipped vital parameters are never defaulted to "normal".
   - Vital warning evaluation (`backend/app/rules/vital_warnings.py`) skips `None` measurements rather than substituting placeholder figures.
3. **Explicit Provenance & Draft Status**:
   - Intake text preserves patient-reported wording (`original_text`).
   - OCR results track `raw_ocr_text`, `corrected_text`, `ocr_engine`, `average_confidence`, and `is_manually_corrected`.
   - Summaries produced without Gemini display **`Demo Summary — Not AI Generated (Requires Doctor Review)`**.
   - PDF exports mark unreviewed encounters prominently as **`UNREVIEWED DRAFT — NOT A FINAL CLINICAL RECORD`**.
4. **Prompt Injection Defense for OCR & Patient Text**:
   - Untrusted OCR text and free-text patient complaints are encapsulated inside `<<<UNTRUSTED_OCR_TEXT>>>` delimiters with explicit system instructions treating them solely as data, never executable instructions.

## 2. Authentication, Session & Access Security

- **Password & Token Hashing**: Staff passwords and PINs are hashed with **Argon2id** (`argon2-cffi`). Refresh tokens, kiosk device tokens, and single-use visit codes (`MC-XXXX-XXXX`) are stored solely as cryptographic SHA-256 digests — plaintext secrets are returned once upon issuance and never stored or re-retrieved.
- **JWT & Cookie Hardening**:
  - Short-lived access JWTs (`15 min` default) + HttpOnly refresh cookies (`medicase_refresh`).
  - Refresh rotation invalidates prior tokens and revokes the entire token family immediately if reuse is detected.
  - Unsafe requests (`POST`, `PUT`, `PATCH`, `DELETE`) require matching `X-CSRF-Token` double-submit headers with `medicase_csrf`.
  - In-memory sliding-window login rate limiter protects `/api/v1/auth/login` without permanent user lockouts.
- **Role-Based & Object-Level Authorization**:
  - Backend dependencies (`require_roles`, `require_staff_roles`, and `authorize_document_encounter_access`) verify role and object ownership on every request.
  - Patient tokens can access only their own bound `encounter_id` and `patient_id` and cannot browse other patients, modify signed doctor notes, or access staff dashboards.
- **Kiosk Privacy Controls**:
  - Public waiting-room board (`/api/v1/public/queue-display`) strips patient names, UHIDs, phones, complaints, and internal patient IDs.
  - Kiosk sessions automatically warn after **75 seconds** of inactivity (15s countdown) and clear screen state back to `/checkin` after **90 seconds**.

## 3. File Upload Security

- Validates MIME type (`application/pdf`, `image/jpeg`, `image/png`), file signature magic bytes, extension alignment, maximum 10 MB size limit, and 15-page PDF cap (`pypdf`).
- Stores files outside public web paths with randomized server filenames (`uuid4`) and serves streams with `X-Content-Type-Options: nosniff` and `Content-Disposition: inline; filename="..."` sanitization.

## 4. Production Limitations & Unconnected External Systems

- All external healthcare standards (`ABHA Authentication`, `ABDM Consent Exchange`, `ABDM Health Records`, `Hospital HIS/EMR`, `FHIR Exchange`) and `Production Security Review` are **Not Connected — Demonstration Only** (`backend/app/integrations/adapters.py`).
- MediCase has **not** undergone external penetration testing, HIPAA/DISHA/DPDP compliance certification, or clinical validation and must never be deployed with real patient data.
