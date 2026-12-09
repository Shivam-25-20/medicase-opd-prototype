# MediCare Integrated — Security & Data Protection Policy

## 1. Educational Prototype Boundaries
**MediCare Integrated** is strictly an academic Computer Applications prototype running with **100% synthetic records**. It is **not certified** for clinical care, regulatory medical device laws (CDSCO MDR 2017 / IEC 62304), or production DPDP Act / HIPAA compliance. Never input real patient names, real Aadhaar/ABHA IDs, real medical files, or production credentials.

---

## 2. Authentication, Password Policy & Role Isolation

| Control | Implementation |
| :--- | :--- |
| **Password Hashing** | Argon2id via `argon2-cffi` (`hash_password` / `verify_password`). |
| **JWT Signing** | HS256 signed tokens (`PyJWT`) with strict `token_type` distinction (`"access"` for portal users vs `"kiosk"` scoped strictly to one encounter/appointment). |
| **Production Secret Guard** | In `ENVIRONMENT=production`, Pydantic startup validation aborts boot if `JWT_SECRET_KEY` matches placeholder defaults or is `< 32` characters. |
| **No Hardcoded Default Admins** | `backend/app/db/seed.py --catalogs-only` runs in production (`ENVIRONMENT=production`), skipping all demo accounts. Local dev accounts read `SEED_DEMO_PASSWORD` or emit an ephemeral runtime password. |
| **Walk-In Temporary Passwords** | Reception sets temporary passwords when creating walk-in patients (`must_change_password=True`). Printed kiosk slips and printed prescriptions **never** include passwords. |
| **Login Rate Limiter** | 5 consecutive failed logins for an email/IP pair trigger a 15-minute lockout (`HTTP 429`). |
| **Cross-Role & Tenant Isolation** | Reception cannot access private clinical answers, OCR findings, summaries, or draft prescriptions (`HTTP 403`). Doctors cannot view/write prescriptions on other doctors' appointments (`HTTP 403`). Kiosk tokens cannot access other encounters or doctor review APIs (`HTTP 403`). |

---

## 3. Prescription, Upload & AI Safeguards
- **Immutable Issued Prescriptions:** Attempting to modify or re-submit a prescription after `status = 'issued'` returns `409 Conflict`. Issued PDF generation escapes XML/HTML entities (`xml.sax.saxutils.escape`) cleanly inside ReportLab.
- **File Uploads & Path Traversal Prevention:** Random 128-bit hex filenames (`secrets.token_hex(16)`) validated via extension/size checks and resolved `os.path.abspath` containment within `settings.UPLOAD_DIR` (gitignored, not mounted publicly).
- **Client-Side OCR:** Tesseract.js runs locally inside the user's browser WebAssembly worker.
- **Anti-Prompt Injection & Sanitized Audit Logs:** Untrusted OCR/symptom strings are delimited/sanitized before Gemini prompts. `audit_events` log metadata, user IDs, event types, and client IPs without dumping clinical narratives or secrets.
- **Zero Secrets in Frontend:** Zero `VITE_` secret environment variables exist anywhere in the React application.
