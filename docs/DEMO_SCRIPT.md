# MediCare Integrated — 5-Minute Academic Demonstration Script

Walk through the complete hospital OPD loop cleanly using only synthetic demonstration accounts.

---

## Preparation (Local Dev)
1. Start backend (`uvicorn.exe backend.app.main:app --port 8000 --reload`) and frontend (`npm run dev --prefix d:\medikiosk-integrated\frontend`).
2. Open **http://localhost:5173**.
3. Sign in locally using any seeded demo email on `/login` alongside your configured `SEED_DEMO_PASSWORD` in `.env` (or watch the backend terminal log for an ephemeral password if unset).

---

## Minute 1: Role Governance & Reception Walk-In Check-In
1. Click **Portal Sign In** -> sign in as **SuperAdmin** (`superadmin@medicare.demo`) at `/admin`:
   - Highlight doctor verification governance (`3 Approved Doctors`, `1 Pending Doctor`) and audit log stream. Sign out.
2. Sign in as **Reception Desk** (`reception@medicare.demo`) at `/reception`:
   - Click **New Walk-In Patient**, register a synthetic patient (e.g., `Kiran Patel (Synthetic)`), set a temporary portal password (`must_change_password=True`), select `Hindi`, and assign today's next open slot with Dr. Ananya Sharma.
   - Click **Confirm Booking & Generate Slip**: highlight the generated printable slip containing **Token OPD-XXX** and single-use **`MK-XXXX-XXXX` code**, explicitly noting **zero passwords are printed on slips**.

---

## Minute 2–3: Hospital Digital Machine (Kiosk) Bilingual Intake & Auto-Delivery
1. Navigate to `/kiosk` (**Hospital Digital Machine**).
2. Switch the large touch toggle to **हिन्दी** (or keep **English**), enter the `MK-XXXX-XXXX` code, and tap **Start Hospital Kiosk Interview**:
   - Point out that redeeming the code consumes it immediately (`409 Conflict` if someone retries the same slip).
3. Grant explicit **Digital Consent** (with Web Speech audio readout option).
4. Complete the grouped **Guided Clinical Interview**:
   - Select multiple primary symptoms (or test an emergency symptom rule such as `Chest Pain` + `Shortness of Breath` to demonstrate the live **112 / 108 Emergency Banner**).
   - Demonstrate Web Speech mic dictation & manual fallback.
5. On **Document Upload**, drop a synthetic lab/prescription file, watch client-side **Tesseract.js OCR** extraction, edit a line, and click **Proceed to Clinical Summary**.
6. Highlight the **Delivered to Consulting Doctor** banner and tap **Finish & Exit Kiosk** (clearing the scoped kiosk session token).

---

## Minute 4–5: Doctor Consultation, Immutable Prescription & PDF Printing
1. Sign in as **Dr. Ananya Sharma** (`dr.sharma@medicare.demo`) at `/doctor`:
   - Observe the patient immediately in **Consultation Queue** with **`Summary Delivered`** (`Hospital Kiosk`), Chief Complaint preview, and any **Red-Flag Alert** badge.
   - Click **Start Consultation**, then open **Open Clinical Summary & Review**.
   - Review/amend the summary draft (`SummaryEditor`), then open the **Digital Prescription** tab.
   - Add Diagnosis, add 2 medicines (`Paracetamol 650mg`, `Levocetirizine 5mg`), and click **Officially Issue & Lock Prescription** -> point out permanent immutability (`RX-YYYY-XXXXXX` generated, inputs locked).
2. Download & open the generated **ReportLab PDF** (`Download Official PDF`), showing synthetic-only disclaimers, medication table, and physician metadata.
3. Optional quick verification: log in as **Reception** (`/reception`) or the **Patient** (`/patient`) to demonstrate issuing the **Print Rx / PDF** directly from Reception Desk and **My Issued Prescriptions**!
