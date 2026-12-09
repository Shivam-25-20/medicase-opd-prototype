# MediCare Integrated — REST API Reference

Base URL: `/api/v1` (Interactive OpenAPI docs available locally at `http://localhost:8000/docs`).

All standard JSON payloads follow the `APIResponse[T]` envelope:
```json
{
  "success": true,
  "message": "...",
  "data": {}
}
```

---

## 1. Authentication & Profiles (`/api/v1/auth`)
- `GET /auth/specialties` — Public clinical specialty catalog.
- `POST /auth/login` — Email/password login returning Argon2id-verified Bearer JWT + `UserOut` (brute-force protected: 5 failures trigger 15m HTTP `429` lockout).
- `POST /auth/register/patient` — Self-registration returning active Patient token + synthetic `SYN-P-XXXX` profile.
- `POST /auth/register/doctor` — Doctor registration creating `DoctorProfile(is_approved=False)` awaiting SuperAdmin verification.
- `GET /auth/me` — Authenticated user + linked patient/doctor profile.
- `POST /auth/change-password` — Verifies current password, updates hash, clears `must_change_password`.

## 2. SuperAdmin Portal (`/api/v1/admin`) *(Role: `superadmin`)*
- `GET /admin/overview` — Cohort counts, doctors, non-admin staff/patient accounts, and sanitized audit logs.
- `POST /admin/receptionists` — Provisions a Reception Desk account.
- `POST /admin/doctors/{doctor_profile_id}/approve` & `/reject` — Manages doctor clinical booking eligibility.
- `POST /admin/users/{user_id}/toggle-active` & `DELETE /admin/users/{user_id}` — Blocks/unblocks or deletes non-self accounts.

## 3. Doctors, Availability & Appointments (`/api/v1/appointments`)
- `GET /appointments/doctors` — Lists **approved** & active doctors (filterable by `specialty_id`, `search`).
- `GET /appointments/doctors/{doctor_id}/slots?date=YYYY-MM-DD` — Computes live open/booked/past time slots.
- `GET / POST /appointments/doctors/my/availability`, `PATCH .../toggle`, `DELETE .../{rule_id}` *(Role: approved `doctor`)* — Configures weekly consultation windows (`15`–`60` min slots, rejects overlapping windows `409`).
- `POST /appointments/book`, `GET /appointments/my` *(Role: `patient`)* — Reserves an open slot (prevents same-day doctor duplicate & concurrent conflicts `409`).
- `POST /appointments/{appointment_id}/cancel` *(`patient` owner, `reception`, or `superadmin`)* — Cancels confirmed appointment & frees slot.
- `POST /appointments/{appointment_id}/start-intake` *(Role: `patient` owner)* — Starts/resumes `online` pre-visit intake session.

## 4. OPD Reception Desk (`/api/v1/reception`) *(Role: `reception`, `superadmin`)*
- `GET /reception/patients?q=...` — Searches synthetic patients by ref, name, or phone.
- `POST /reception/patients/walkin` — Creates walk-in synthetic patient + temporary portal password (`must_change_password=True`).
- `GET /reception/appointments?date=YYYY-MM-DD` — Lists OPD queue with active masked kiosk hints & issued Rx availability.
- `POST /reception/appointments` — Schedules slot (`booking_channel='reception'`) and optionally emits single-use `MK-XXXX-XXXX` slip.
- `POST /reception/appointments/{appointment_id}/kiosk-code` — Re-issues new single-use kiosk code and revokes prior unredeemed codes.
- `POST /reception/kiosk-codes/{code_id}/revoke` — Immediately invalidates an unredeemed kiosk code.

## 5. Hospital Digital Machine (`/api/v1/kiosk`)
- `POST /kiosk/redeem` — Unauthenticated hospital lobby endpoint that redeems a single-use `MK-XXXX-XXXX` code, starts/resumes `kiosk_machine` encounter, and returns a scoped short-lived `kiosk_token` JWT.
- `GET /kiosk/session` *(Bearer: `kiosk_token`)* — Refreshes active kiosk session metadata.

## 6. Intake Workflow (`/encounters`, `/consents`, `/interviews`, `/documents`, `/summaries`)
- Appointment-linked encounters enforce strict actor scope whenever Bearer tokens are sent (`kiosk` scoped to own encounter, `patient` scoped to own encounters, `doctor` scoped to assigned appointments, `reception` denied `403` on clinical answers/documents/summaries).
- `POST /encounters/{encounter_id}/complete` automatically triggers `generate_or_get_summary` when active consent is present and updates `appointment.intake_status = "summary_ready"`.

## 7. Consultation Queue & Digital Prescriptions (`/consultations`, `/prescriptions`)
- `GET /consultations/doctor/queue` *(approved `doctor`)* — Assigned OPD consultations with automatic summary delivery & red-flag triage indicators.
- `POST /consultations/{appointment_id}/start` & `/complete` *(assigned approved `doctor`)* — Transitions appointment status.
- `GET /prescriptions/my` *(Role: `patient`)* — Patient's officially issued prescriptions.
- `GET /prescriptions/doctor/my`, `GET/PUT /prescriptions/appointment/{appointment_id}` *(assigned approved `doctor`)* — Drafts (`action='draft'`) or permanently locks (`action='issue'`) `RX-YYYY-XXXXXX` prescriptions after consultation start (`409` on post-issue edits).
- `GET /prescriptions/{prescription_id}` & `/pdf` — Streams JSON detail and ReportLab A4 PDF (`application/pdf`) for issued prescriptions to owning patient, issuing doctor, Reception Desk (printing), or SuperAdmin.

## 8. Analytics, Health & Integrations
- `GET /analytics/dashboard` — Live database metrics & distributions.
- `GET /integrations/status` — Explicitly reports ABHA/ABDM/HIS/FHIR as disconnected.
- `GET /health` & `GET /api/v1/health` — Database & Gemini readiness probe.
