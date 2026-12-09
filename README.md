# MediCare Integrated: Hospital OPD Appointment, Bilingual Kiosk Intake, Clinical History & Digital Prescription System

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![React 18](https://img.shields.io/badge/React-18.3-61dafb.svg)](https://react.dev/)
[![TailwindCSS](https://img.shields.io/badge/TailwindCSS-3.4-38bdf8.svg)](https://tailwindcss.com/)
[![ReportLab PDF](https://img.shields.io/badge/PDF-ReportLab-red.svg)](https://www.reportlab.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

> **ACADEMIC PROTOTYPE NOTICE & NON-CLINICAL DISCLAIMER**  
> **MediCare Integrated** is an educational demonstration prototype designed for conventional Indian hospital outpatient departments (general OPD, non-Ayurvedic). **It is NOT a certified clinical medical device.** It does not independently diagnose, recommend treatment, or dispense live medical therapy. All patients, clinicians, encounters, documents, and prescriptions in this repository are **100% synthetic**. External national health gateways (ABHA, ABDM, Hospital HIS/EMR, FHIR) are **NOT connected** (`Not connected — demonstration only`).

---

## Table of Contents
1. [Problem Statement & Integrated OPD Workflow](#problem-statement--integrated-opd-workflow)
2. [Core User Roles](#core-user-roles)
3. [Key Capabilities & Features](#key-capabilities--features)
4. [Architecture & Technology Stack](#architecture--technology-stack)
5. [Prerequisites](#prerequisites)
6. [Windows PowerShell Setup & Local Run](#windows-powershell-setup--local-run)
7. [Automated Test Suite & Frontend Build](#automated-test-suite--frontend-build)
8. [Deployment Guide (GitHub + Render + Vercel + Supabase)](#deployment-guide-github--render--vercel--supabase)
9. [Security, Free-Tier Quotas & Known Limitations](#security-free-tier-quotas--known-limitations)
10. [Documentation Index](#documentation-index)

---

## 1. Problem Statement & Integrated OPD Workflow
In busy Indian hospital OPDs, physicians often spend under 3–5 minutes per consultation. Manual demographic registration, repetitive symptom questioning across English/Hindi language barriers, deciphering paper prescriptions/reports, and handwritten prescription pads slow down patient flow.

**MediCare Integrated** unifies the full end-to-end OPD lifecycle into one cohesive system:
1. **Book Appointment (Online or Reception Desk):**
   - Online patients filter approved physicians by department, browse live open schedule slots, and reserve a slot (`uq_active_doctor_appointment_slot` database constraint prevents double-booking).
   - Walk-in patients register at the **Reception Desk** (reception assigns an OPD slot, sets a private temporary portal password with forced password rotation on first login, and prints a **single-use Hospital Digital Machine code** `MK-XXXX-XXXX` without printing any password on the slip).
2. **Pre-Visit Clinical Interview (Online Portal OR Hospital Digital Machine):**
   - Patients start intake directly from their online portal booking **or** walk up to the lobby **Hospital Digital Machine (`/kiosk`)** and redeem their one-time `MK-XXXX-XXXX` code.
   - Guided bilingual (`English` / `हिन्दी`) intake with grouped 4–5 question screens, multi-select complaints, Web Speech API dictation (`en-IN` / `hi-IN`) + speech synthesis, client-side **Tesseract.js** OCR for prescriptions/lab reports, and deterministic **emergency red-flag alerts** (`112 / 108`).
3. **Automatic Summary Delivery to Doctor:**
   - Upon encounter completion, MediCare automatically organizes answers and OCR findings into a provenance-tagged draft summary (`Patient-reported`, `OCR-extracted`, `AI-organized` via Google Gemini free tier or deterministic offline demo fallback) and delivers it directly to the consulting physician's **Consultation Queue**.
4. **Doctor Consultation & Immutable Digital Prescription (`RX-YYYY-XXXXXX`):**
   - The assigned doctor starts consultation, reviews/amends the clinical summary draft (recording versioned `summary_revisions`), opens the **Digital Prescription Composer**, and officially issues & locks a tamper-evident digital prescription.
   - Issued prescriptions generate downloadable **ReportLab PDFs** printable by both the patient (in their portal) and Reception Desk (to hand a physical printout to walk-in patients).

---

## 2. Core User Roles

| Role | Responsibilities & Access Boundaries |
| :--- | :--- |
| **Patient** (`/patient`) | Self-register or sign in with Reception-assigned temporary credentials (`must_change_password`), search approved doctors, book/cancel slots, complete online or kiosk intake, view delivered clinical summaries, view & print issued `RX-YYYY-XXXXXX` PDFs. Isolated strictly to own records. |
| **Doctor** (`/doctor`) | Self-register (pending SuperAdmin approval before bookable), configure weekly OPD availability windows, review incoming pre-visit intake summaries & red flags in Consultation Queue, start/complete consultations, draft & permanently issue digital prescriptions. Isolated strictly to own appointments. |
| **Reception Desk** (`/reception`) | Provisioned exclusively by SuperAdmin. Search or register walk-in synthetic patients with a temporary portal password, book OPD slots, issue/re-issue/revoke single-use `MK-XXXX-XXXX` kiosk slips, print **issued** prescriptions (`403` blocked from private clinical interviews/summaries/drafts). |
| **SuperAdmin** (`/admin`) | Approve/reject doctor registrations, provision Reception Desk accounts, activate/block or remove non-self users, inspect clinic audit logs & operational Recharts analytics (`403` blocked from editing clinical notes as non-physician). |

> **Demo Authentication Notice:** Local development demo accounts are seeded only when `ENVIRONMENT != "production"`. Never ship local evaluation passwords or `.env` files to production.

---

## 3. Key Capabilities & Features

- **Double-Booking Prevention:** Database partial unique index `uq_active_doctor_appointment_slot` ensures two patients cannot concurrently reserve the same doctor/date/time slot unless cancelled.
- **Single-Use Kiosk Check-In Tokens:** Kiosk codes (`MK-XXXX-XXXX`) are stored as SHA-256 digests (`code_hash`), expire after `KIOSK_CODE_TTL_MINUTES`, revoke prior unredeemed codes when re-issued, and mint short-lived encounter-scoped kiosk JWTs upon single-use redemption.
- **Argon2id & Brute-Force Protection:** Passwords use `argon2-cffi`; logins lock for 15 minutes (`429`) after 5 consecutive failures per email/IP.
- **Bilingual English & Hindi:** Centralized dictionaries (`frontend/src/i18n/`) across patient registration, consent templates, guided questions, validation errors, and red-flag instructions.
- **Document Processing & OCR Privacy:** PDF/JPEG/PNG validation + randomized hexadecimal storage names prevent path traversal; Tesseract.js OCR runs locally in the browser.
- **Immutable Prescriptions + ReportLab PDF:** Once issued, `POST/PUT` edits return `409 Conflict`. Issued prescriptions render formatted ReportLab A4 PDFs with academic disclaimers.

---

## 4. Architecture & Technology Stack

- **Frontend:** React 18, Vite, TypeScript, Tailwind CSS, React Router v6, TanStack React Query, React Hook Form + Zod, Recharts, Lucide React, Tesseract.js, Browser Web Speech API.
- **Backend:** Python 3.11+ (tested on 3.13), FastAPI, Uvicorn, SQLAlchemy 2.x, SQLite (local) / PostgreSQL via `psycopg[binary]` (Supabase), Pydantic v2, `google-genai` SDK, `argon2-cffi`, `PyJWT`, `reportlab`, `python-multipart`.
- **Testing:** `pytest` + Starlette `TestClient` (`HTTPX`) + TypeScript (`tsc`) + Vite production build.

---

## 5. Prerequisites
- **Python:** 3.11, 3.12, or 3.13 (`python --version`)
- **Node.js:** v18+ / v20+ / v24+ (`node --version` & `npm --version`)

---

## 6. Windows PowerShell Setup & Local Run

### Step 1: Configure Virtual Environment & Backend Dependencies
```powershell
cd d:\medikiosk-integrated
python -m venv venv
.\venv\Scripts\python.exe -m pip install --upgrade pip
.\venv\Scripts\pip.exe install -r backend\requirements.txt
```

### Step 2: Configure Environment Variables
Copy `.env.example` to `.env` (never commit `.env`):
```powershell
Copy-Item .env.example .env
```
Set a strong local password in `.env` for development demo accounts (`SEED_DEMO_PASSWORD=YourLocalDemoPass@2026`). Optionally set `GEMINI_API_KEY` (leave empty to use the clearly labelled deterministic demo summary fallback).

### Step 3: Seed Synthetic Demo Data (Optional Standalone Run)
Starting the backend automatically creates tables and seeds development data if empty; you can also run:
```powershell
Set-Location d:\medikiosk-integrated
.\venv\Scripts\python.exe -m backend.app.db.seed
```
For production databases (catalogs only — zero demo credentials):
```powershell
.\venv\Scripts\python.exe -m backend.app.db.seed --catalogs-only
```

### Step 4: Install Frontend Packages & Run Both Servers
```powershell
cd d:\medikiosk-integrated\frontend
npm install
```
Open two PowerShell terminals:
- **Terminal 1 (Backend API on port 8000):**
  ```powershell
  Set-Location d:\medikiosk-integrated
  .\venv\Scripts\uvicorn.exe backend.app.main:app --host 127.0.0.1 --port 8000 --reload
  ```
- **Terminal 2 (Frontend Vite Dev Server on port 5173):**
  ```powershell
  npm run dev --prefix d:\medikiosk-integrated\frontend
  ```
Open **http://localhost:5173** in your browser. Interactive OpenAPI Swagger docs are at **http://localhost:8000/docs**.

---

## 7. Automated Test Suite & Frontend Build

```powershell
# Backend full integration & unit test suite (requires zero external API keys)
Set-Location d:\medikiosk-integrated
.\venv\Scripts\pytest.exe backend\tests -v

# Frontend TypeScript check & production Vite build
npm run build --prefix d:\medikiosk-integrated\frontend
```

---

## 8. Deployment Guide (GitHub + Render + Vercel + Supabase)

1. **Supabase (PostgreSQL Database):**
   - Create a free Supabase project and copy the Transaction or Session Pooler Postgres URI (`postgresql://...`).
   - MediCare automatically normalizes `postgres://` / `postgresql://` to `postgresql+psycopg://` and configures `prepare_threshold=None` for PgBouncer compatibility.
2. **Render (Backend via [render.yaml](file:///d:/medikiosk-integrated/render.yaml)):**
   - Connect your GitHub repository to Render (`Web Service`, Python runtime) with **Root Directory** left **blank** (repository root) so `backend.app.main:app` resolves cleanly.
   - Start command: `uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT`.
   - Set environment variables: `ENVIRONMENT=production`, `DATABASE_URL` (Supabase Session Pooler URI with `sslmode=require`), `CORS_ORIGINS` (your exact `https://your-app.vercel.app` URL — never `*`), `JWT_SECRET_KEY` (auto-generated by Render Blueprint or 64-char hex secret), and optional `GEMINI_API_KEY`.
   - When overwriting an older deployment's Supabase database, reset legacy tables before deploying so the schema initializes cleanly.
   - In `ENVIRONMENT=production`, startup seeds only clinical specialties (`--catalogs-only`), and refuses placeholder JWT secrets. To load optional synthetic demo accounts on Render Shell, set `SEED_DEMO_PASSWORD` (8+ chars) and run `python -m backend.app.db.seed --seed-demo`.
3. **Vercel (Frontend via [frontend/vercel.json](file:///d:/medikiosk-integrated/frontend/vercel.json)):**
   - Set **Root Directory** to `frontend`.
   - Set `VITE_API_BASE_URL` to `https://<your-render-service>.onrender.com/api/v1`.
   - **Never** add `GEMINI_API_KEY` or `JWT_SECRET_KEY` to Vercel frontend env vars.

---

## 9. Security, Free-Tier Quotas & Known Limitations
- **Free-Tier Hosting Limits:** Render free tier sleeps after inactivity (~30–60s cold start) and uses an ephemeral local filesystem (`backend/uploads/` files do not persist across redeploys or restarts unless moved to object storage like S3/R2/Supabase Storage).
- **Gemini Free Tier Limits:** Calls stay strictly on the Python backend; rate limits or missing keys fall back transparently to `deterministic_demo_fallback`.
- **Browser Web Speech API:** Requires Chrome/Edge or supported browsers over HTTPS/localhost; speech synthesis/recognition availability varies by OS/browser (text & touch choices remain available everywhere).
- **ABHA / ABDM / HIS / FHIR:** Not connected (`GET /api/v1/integrations/status` reports `Not connected — demonstration only`).

---

## 10. Documentation Index
- [System Architecture](file:///d:/medikiosk-integrated/docs/ARCHITECTURE.md)
- [Database Schema](file:///d:/medikiosk-integrated/docs/DATABASE.md)
- [REST API Reference](file:///d:/medikiosk-integrated/docs/API.md)
- [Security & Data Protection Policy](file:///d:/medikiosk-integrated/docs/SECURITY.md)
- [5-Minute Academic Demo Script](file:///d:/medikiosk-integrated/docs/DEMO_SCRIPT.md)
