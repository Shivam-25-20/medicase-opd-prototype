# MediCase Live Academic Demonstration Script

Use this step-by-step walkthrough during academic project evaluations. Remember that all records are **synthetic**.

## Preparation (Before Demo)

1. Ensure the backend API (`http://localhost:8000`) and frontend (`http://localhost:5173`) are running with seeded synthetic data (`python -m app.db.seed`).
2. Keep the credentials printed by the seed command handy for:
   - Receptionist (`reception.demo`)
   - Triage Nurse (`nurse.demo`)
   - General Medicine Doctor (`dr.genmed`)
   - Hospital Admin (`admin.demo`)
3. Optionally test Gemini AI mode by configuring a valid `GEMINI_API_KEY` in `.env`, or leave it blank to demonstrate deterministic `Demo Summary — Not AI Generated` fallback mode.

---

## Walkthrough Steps (~8–10 Minutes)

### Step 1: Landing Page & Public Queue Display
1. Open `http://localhost:5173`. Highlight the **Academic Prototype Banner**, **English / हिन्दी** toggle in the header, and conventional general-hospital OPD scope.
2. Open `/queue-display` in another tab to show the **Public Waiting-Room Board** — emphasize that patient names, UHIDs, and clinical info are hidden.

### Step 2: Reception Registration, Duplicate Check & Walk-In Token (`/reception`)
1. Sign in as `reception.demo`.
2. Click **Register New Synthetic Patient**, enter a name similar to a seeded patient (e.g., `"Ramesh Kumar"`), and click **Check for Duplicates** to show the phonetic/match duplicate alert requiring explicit manual review confirmation.
3. Cancel registration and instead select seeded patient **`Ramesh Kumar (Synthetic)` (`MC-SYN-2026-0001`)**.
4. Switch briefly to **Book Appointment**, create a slot, confirm it, or switch to **Walk-In OPD Token**, select **General Medicine** and **Hindi (`हिन्दी`)**, and click **Generate OPD Token & Visit Code**.
5. Show the generated **Printable OPD Token Slip**, **QR Code**, and single-use check-in code (`MC-XXXX-XXXX`), then click **Test Code in Kiosk**.

### Step 3: Bilingual Patient Kiosk Intake & Emergency Rule (`/checkin` -> `/kiosk/intake/:id`)
1. Redeem the single-use code (show that reusing the same code fails cleanly).
2. Point out the bilingual **Digital Consent** screen and accept consent.
3. On Step 1 (**Present Illness**), enter `"सीने में दर्द और सांस लेने में कठिनाई"` (or English `"Chest pain and breathing difficulty"`), select onset + duration, and click **Save & Continue** to trigger the **Deterministic Emergency Warning Banner** (independent of Gemini).
4. Show conditional General Medicine questions, optional **Medical Documents & OCR** step (upload a synthetic JPEG/PNG/PDF prescription or run OCR + manual correction), and **Review & Submit**.
5. Optionally pause for 75 seconds to demonstrate the **15-second inactivity privacy countdown**.

### Step 4: Nurse Triage & Vital Signs (`/nurse`)
1. Sign in as `nurse.demo`.
2. Observe the submitted encounter prioritized in the Triage Queue.
3. Enter vital measurements (e.g. `BP: 134/86`, `Pulse: 96`, `Temp: 39.6°C`, `SpO2: 91%`) — note that unmeasured fields (`RR`, `Height`, `Weight`) remain blank without fabrication.
4. Click **Save Vital Measurements** to observe automatic demonstration red-flag rules (`DEMO_LOW_SPO2`, `DEMO_HIGH_TEMP`). Acknowledge or escalate a warning event.

### Step 5: Doctor Consultation, Summary Draft, Follow-Up, Allergy Cross-Check & Hindi PDF (`/doctor`)
1. Sign in as `dr.genmed`, click **Call Next** (watch `/queue-display` update to **Called**), and open the patient workspace.
2. Click **Generate Demo Summary** (or AI Summary if `GEMINI_API_KEY` is configured). Emphasize explicit provenance badges (`Patient-reported`, `Staff-recorded`, `OCR-Extracted — Unverified`) and clear `Demo Summary — Not AI Generated` labeling when fallback runs.
3. Open **Follow-Up Comparison** to inspect the automated objective BP comparison against the seeded historical encounter (`148/92 mmHg` -> `134/86 mmHg`).
4. Open **Clinical Note & Sign-Off**, click **Export PDF** first to verify the unsigned PDF prints **`UNREVIEWED DRAFT — NOT A FINAL CLINICAL RECORD`** alongside properly shaped Devanagari Hindi script.
5. Open **Prescription & Allergies**, enter `Augmentin 625mg`, and click **Run Allergy Cross-Check** to trigger the `Penicillin` cross-reactivity conflict warning.
6. Author and **Sign & Finalize Note**, then download the signed PDF again to confirm it now prints **`DOCTOR-REVIEWED & SIGNED`**.

### Step 6: Analytics, Admin Console & Honest Integrations (`/analytics`, `/admin`, `/integrations`)
1. Sign in as `admin.demo` (or open `/analytics` as doctor) to show real SQL-computed KPIs, Recharts charts, date/department filters, and sample sizes (`n=...`).
2. Open `/admin` to show revocable Kiosk Device registrations, Department Bilingual Intake Template versioning, and Security Audit Log entries.
3. Open `/integrations` to point out ABHA/ABDM, HIS/EMR, and FHIR explicitly marked **`Not Connected — Demonstration Only`**.
