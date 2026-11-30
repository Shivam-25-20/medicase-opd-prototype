# MediCase — AI-Assisted Patient Case-Taking & Clinical Documentation System

> **Academic & Clinical Safety Notice**
> MediCase is an **educational software prototype** designed for outpatient department (OPD) documentation workflows in a **conventional general hospital**.
> - It is **not** a validated clinical product or medical device.
> - It uses **synthetic patient data only**. Never upload or enter real patient records, Aadhaar numbers, or live ABHA IDs.
> - It **never automatically diagnoses** a patient and **never prescribes or recommends treatment**.
> - Every AI-assisted or deterministic summary remains an **unverified draft** until reviewed, edited if needed, and signed by an authorized doctor.
> - All clinical/emergency warning rules are **demonstration rules**; absence of a warning does not confirm clinical safety.
> - All external integrations (ABHA/ABDM, Hospital HIS/EMR, FHIR) are **Not Connected — Demonstration Only**.
> - MediCase models **conventional general-hospital OPD** departments only (`GEN_MED`, `ENT`, `ORTHO`, `DERM`, `PEDS`) and excludes Ayurvedic modules or terminology.

---

## Core Capabilities

1. **OPD Reception, Patient Search & Duplicate Review**
   - Patient registration with synthetic UHID generation (`MC-SYN-YYYY-NNNN`), normalized phonetic/phone/DOB duplicate checking, and documented manual confirmation when distinct patients share similar attributes.
   - Appointment booking (with transaction-safe doctor slot overlap prevention), confirmation, cancellation, and conversion into OPD encounters.
   - Walk-in encounters with atomic DB-backed per-department daily OPD tokens (`GM-001`, `ENT-001`, etc.), single-use 8-character visit check-in codes (`MC-XXXX-XXXX`, cryptographic hash stored only), revocable QR check-in codes, and printable token slips.
2. **Bilingual Patient Kiosk Intake (`English` / `हिन्दी`)**
   - Single-use visit code redemption (`POST /api/v1/kiosk/redeem`) with optional revocable kiosk device tokens (`X-Kiosk-Token`).
   - Explicit bilingual digital consent enforcement and consent withdrawal before consultation.
   - Guided multi-step interview (`Present Illness`, `Department Questions`, `Medical History & Allergies`, `Review of Systems`, `Medical Documents`, `Review & Submit`) preserving patient-reported wording and explicit uncertainty states (`reported_present`, `reported_absent`, `not_asked`, `not_provided`, `unable_to_answer`).
   - Optional Web Speech API voice input / read-aloud with full manual fallback, deterministic emergency symptom warning banners, and a **90-second** inactivity timeout (**15-second** countdown warning).
3. **Document Upload, Compression & Browser OCR (`PDF.js` + `Tesseract.js`)**
   - Private non-public document storage (`./storage/uploads`) validating extension, MIME type, magic bytes, 10 MB limit, and max 15 PDF pages.
   - Client-side JPEG/PNG downscaling before upload, inline PDF/image preview, `Tesseract.js` OCR extraction (`eng`, `hin`, `eng+hin`), cancellation support, and manual fallback/correction preserving raw OCR vs. corrected text provenance.
4. **Nurse Triage & Vital Signs**
   - Encounter queue sorted with escalated cases first; vital sign recording (`BP`, `Pulse`, `RR`, `Temperature`, `SpO2`, `Height`, `Weight`) and nurse observations.
   - Configurable demonstration warning thresholds (`DEMO_LOW_SPO2`, `DEMO_LOW_SBP`, `DEMO_HIGH_SBP`, `DEMO_HIGH_PULSE`, `DEMO_HIGH_TEMP`) that skip missing values without fabrication and support acknowledgement, priority escalation, and reasoned override.
5. **Doctor OPD Desk, Gemini AI / Deterministic Demo Drafts & Bilingual PDF Export**
   - Doctor queue management (`call-next`, `call`, `recall`, `no-show`, department `transfer`).
   - Structured clinical history drafts generated via the official `google-genai` Python SDK when `GEMINI_API_KEY` is configured cleanly, or via an explicit **Deterministic Demo Summary (`Demo Summary — Not AI Generated`)** fallback when unavailable or invalid.
   - Allergy catalog cross-check (`Penicillin`, `NSAIDs`, `Sulfa`, etc.) during prescription drafting and sign-off; clinical note signing + traceable post-signature amendments; objective follow-up encounter & vital comparison.
   - Bilingual **English + Devanagari Hindi** encounter PDF export powered by `fpdf2` + HarfBuzz (`uharfbuzz`) and bundled static Noto Sans / Noto Sans Devanagari fonts, stamping unsigned exports as `UNREVIEWED DRAFT — NOT A FINAL CLINICAL RECORD`.
6. **Public Queue Display, Real Database Analytics & Admin Console**
   - PII-free public waiting-room board (`/queue-display`) displaying Waiting and Called tokens with doctor & consultation room.
   - Recharts analytics (`/analytics`) backed by real SQL aggregations with date/department filters and explicit sample sizes (`n`).
   - Admin Console (`/admin`) for kiosk device tokens, staff & departments overview, versioned bilingual intake template publishing, and audit logs.

---

## Technology Stack

- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, React Router v7, TanStack Query, React Hook Form + Zod, Axios, Recharts, Lucide React, `pdfjs-dist`, `tesseract.js`, `qrcode.react`, Vitest + Testing Library.
- **Backend**: Python 3.11+ (verified on 3.13), FastAPI, Uvicorn, SQLAlchemy 2.x, Alembic migrations, Pydantic v2, `argon2-cffi`, `PyJWT`, `google-genai`, `pypdf`, `fpdf2` + `uharfbuzz`, `psycopg[binary]`, `pytest`.
- **Database**: SQLite for local academic development; PostgreSQL-compatible schema, transactions, and URL normalization (`postgres://` / `postgresql://` -> `postgresql+psycopg://`) for hosted deployment.

---

## Local Setup & Execution

### 1. Environment Configuration
Copy the template environment file (keep `.env` out of Git):
```powershell
Copy-Item .env.example .env
```
Important variables in `.env`:
- `SECRET_KEY`: Random 64-char hex secret for JWT signing (`python -c "import secrets; print(secrets.token_hex(32))"`). In `production`, placeholder or weak secrets are rejected on startup.
- `DATABASE_URL`: Defaults to `sqlite:///./medicase_dev.db`.
- `GEMINI_API_KEY`: **Optional**. Leave empty to run cleanly in deterministic Demo Summary mode. If supplied, it stays strictly in backend `.env` and is **never** sent to the browser or committed to Git.

### 2. Backend Setup (FastAPI + Alembic + Seed)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Apply all database tables via Alembic
alembic upgrade head
```

Choose one seeding mode:
- **Catalogs only (safe for any environment, creates NO user accounts or synthetic patients):**
  ```powershell
  python -m app.db.seed --catalogs-only
  ```
- **Local Academic Demo Mode (creates reference catalogs, synthetic patients, and ephemeral random local-dev passwords printed once to stdout unless `--demo-password` or `SEED_DEMO_PASSWORD` is provided):**
  ```powershell
  python -m app.db.seed
  ```
  Demo usernames created in local-dev seed mode: `reception.demo`, `nurse.demo`, `dr.genmed`, `dr.ent`, and `admin.demo`. No hardcoded passwords are stored in source control.

Start the backend API server:
```powershell
uvicorn app.main:app --reload --port 8000
```
API docs: `http://localhost:8000/docs` • Health probe: `http://localhost:8000/health`

### 3. Frontend Setup (React + Vite)
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

---

## Optional Gemini API Setup (Free Tier)

1. Obtain a free-tier API key from Google AI Studio (`aistudio.google.com`). Free-tier usage is subject to Google's current rate/daily quotas and regional terms; billing is only incurred if you enable paid billing in Google Cloud.
2. Add `GEMINI_API_KEY=...` to your local `.env` (or hosting provider environment settings). Never prefix it with `VITE_`.
3. If `GEMINI_API_KEY` is blank, rate-limited, offline, or returns malformed JSON, MediCase logs the event and automatically switches to **Demo Summary — Not AI Generated (`deterministic_demo`)** without blocking doctor workflows.

---

## Testing & Quality Verification

```powershell
# Backend tests (from backend/)
pytest -v

# Frontend static checks, unit/workflow tests, and production bundle (from frontend/)
npm run typecheck
npm run lint
npm test
npm run build
```

---

## Deployment Configuration (Free-Tier Friendly, No Docker Required)

- **`render.yaml` & `backend/Procfile`**: Configures the FastAPI service (`alembic upgrade head && python -m app.db.seed --catalogs-only && uvicorn app.main:app --host 0.0.0.0 --port $PORT`) with `APP_ENV=production`, `COOKIE_SECURE=true`, generated `SECRET_KEY`, and `/health` check.
- **`frontend/vercel.json`**: Configures SPA fallback rewrites (`/(.*) -> /index.html`) and security headers for Vercel/static frontend hosting. Set `VITE_API_BASE_URL` to your deployed backend URL (e.g. `https://your-api.onrender.com/api/v1`) and add your frontend origin to `CORS_ORIGINS` on the backend.
- **Persistence Note**: Free web hosting tiers often have ephemeral local disks; configure a hosted PostgreSQL `DATABASE_URL` instead of SQLite if encounter data or uploaded documents need to survive restarts.

---

## Additional Documentation

- [Architecture & Data Model](docs/ARCHITECTURE.md)
- [API Reference](docs/API_REFERENCE.md)
- [Security, Privacy & Clinical Safety](docs/SECURITY_AND_SAFETY.md)
- [Classroom & Live Demo Script](docs/DEMO_SCRIPT.md)
#   m e d i c a s e - o p d - p r o t o t y p e  
 