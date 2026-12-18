# MediBook-4 — Clinic Appointment System

Service-Oriented Architecture team project for **IS434**.

A booking and billing system for a private clinic: one Java JSP web application (UI + API
gateway) and five Python Flask microservices. Each service owns its tables and runs on its own
port; services talk only over REST with JSON.

> **Status:** Phase 3 (full system) — submission build. Required Phase 3 features and the optional
> F2 reschedule bonus (API + JSP UI) are implemented. The whole stack, including the web app runs
> with Docker Compose.
>
> Full specification: [`docs/PRD.md`](docs/PRD.md)

---

## Team parameters

Assigned on Google Classroom: **`T = 4`** (30 Nov 2026).

| Parameter | Formula | Value (`T = 4`) |
|---|---|---|
| Clinic name | `MediBook-T` | `MediBook-4` |
| Booking fee (EGP, never insured) | `20 + T` | `24.00` |
| Loyalty threshold (completed visits) | `3 + (T mod 3)` | `4` |
| Loyalty discount | `10%` | `10%` |

`T` appears in exactly one place per unit — one constant in each `config.py` and one key in the
web app's `config.properties`. Everything else is derived. Using another team's values scores zero.

## Implementation approach

**Official:** `mysql-connector-python` with hand-written, parameterized SQL.

The optional Lab 08 stack (SQLAlchemy, Flask-Migrate, Flask-RESTful) is **not** used; it earns no
extra marks. The comparison and the reasons are in PRD §5.5.

---

## Team and ownership

| Role | Member | ID | Owns |
|---|---|---|---|
| O1 | Ziad El Sayed Mohammed *(leader)* | 20230152 | Appointment Service (5001) + project structure |
| O2 | Basmala Mamdouh Ismail | 20230092 | Doctor & Schedule Service (5002) + database |
| O3 | Abdelrahman Mohamed Sayed | 20230215 | Billing Service (5003) |
| O4 | Nourhan Mohammed Ahmed | 20230560 | Patient Service (5004) + README |
| O5 | Mohammed Saad | 20231141 | Notification Service (5005) + Postman collection |
| O6 | Yousef Hossam Morsi | 20230491 | JSP web app (8080) |

**Shadow pairs (PRD §18.2):** O1 ↔ O2 (Appointment + Doctor), O3 ↔ O4 (Billing + Patient),
O5 ↔ O6 (Notification + JSP). Shadow partners review each other's PRs, write their partner's
Postman requests, and can explain and modify the partner's component live.

---

## Components

| Component | Technology | Port | Owns tables |
|---|---|---|---|
| Web app (UI + API gateway) | Java JSP + Jakarta Servlets, Tomcat 10.x | 8080 | — |
| Appointment Service | Python 3.8+ / Flask | 5001 | `appointments` |
| Doctor & Schedule Service | Flask + MySQL | 5002 | `doctors`, `slots` |
| Billing Service | Flask + MySQL | 5003 | `insurance_plans`, `invoices` |
| Patient Service | Flask + MySQL | 5004 | `patients` |
| Notification Service | Flask + MySQL | 5005 | `notification_log` |
| Database | MySQL 8.0, db `clinic_system` | 3306 | — |

Each service folder contains exactly three files: `app.py`, `config.py`, `requirements.txt`.

---

## Repository layout

```
medibook-4/
├── README.md
├── Dockerfile                  one image for all five Python services
├── docker-compose.yml          MySQL + five services + webapp
├── docs/PRD.md
├── database/
│   ├── schema.sql
│   ├── sample_data.sql
│   ├── reset-db.ps1            fresh Docker volume + count verification (Windows)
│   └── seed-demo-patients.ps1  four demo accounts via the Patient API (no SQL inserts)
├── docker/
│   └── initdb/03-grant.sql     Docker-only DB user grant
├── services/
│   ├── appointment/
│   ├── doctor/
│   ├── billing/
│   ├── patient/
│   └── notification/
├── webapp/                     the JSP/Servlet project (owner O6)
│   ├── Dockerfile              Maven WAR build → Tomcat 10.1
│   └── src/main/webapp/        JSPs, shared header/footer, css/app.css
└── postman/
    ├── medibook-4.postman_collection.json
    └── medibook-4.postman_environment.json
```

---

## Quick start (Windows, Docker)

Install **Docker Desktop** and open a PowerShell terminal in the project folder.

1. Start the complete stack (MySQL, the five services, and the web app):

   ```powershell
   docker compose up -d --build
   docker compose ps
   ```

   On its first start, Docker creates the database and seeds sample doctors, slots, and insurance
   plans. The `webapp` image builds `medibook.war` with Maven and deploys it to Tomcat automatically.

   For a guaranteed fresh demo database (erases the Docker volume, re-seeds and verifies the
   counts), recreate the stack and create the four demo accounts:

   ```powershell
   .\database\reset-db.ps1
   docker compose up -d --build
   .\database\seed-demo-patients.ps1
   ```

2. Open **http://localhost:8080/medibook/**.

3. Select **Create an account** and register, or sign in with a demo account such as
   `demo.gold@medibook.local` / `demo1234` (password for all demo accounts).

4. From the UI:
   - **Doctors**: browse doctors, filter by specialty, view available times, see the price
     breakdown, and confirm a booking.
   - **My appointments**: see every appointment and its status; cancel a confirmed appointment or
     reschedule it to another available time with the same doctor.
   - **Doctor dashboard**: pick a doctor and date, see that day's patients, and mark a confirmed
     visit as completed.

Check that `http://localhost:5004/health` shows the Patient service as `UP`. View output with
`docker compose logs -f appointment` (or `webapp`, `patient`, etc.). Stop everything with
`docker compose down`. Data is retained; only use `docker compose down -v` when you intend to
erase the Docker database and its demo data.

`docs/PRD.md` documents every endpoint and page. The servlets behind the pages live in
`webapp/src/main/java/com/medibook/servlet/`, the JSPs in `webapp/src/main/webapp/`, and the
local service URLs plus HTTP timeout in `webapp/src/main/resources/config.properties`. Docker
overrides those URLs with `PATIENT_SERVICE_URL`, `DOCTOR_SERVICE_URL`, `BILLING_SERVICE_URL`,
`APPOINTMENT_SERVICE_URL`, and `NOTIFICATION_SERVICE_URL` service-name addresses. API testing is
described in [Postman](#4-postman), and the full walkthrough is in the
[Phase 3 demo script](#phase-3-demo-script).

## Alternative manual setup

### Prerequisites

MySQL 8.0 · Python 3.8+ · JDK 17+ and Tomcat 10.x · Postman

### 1. Database

```bash
mysql -u root -p < database/schema.sql
mysql -u root -p < database/sample_data.sql
```

This creates `clinic_system`, the seven tables, the limited `clinic_user` account
(`SELECT, INSERT, UPDATE` only — no `DELETE`), 5 doctors, 20 slots and 3 insurance plans.

Slots are seeded for **today and tomorrow**, so the doctor dashboard's default date is never
empty. Re-import the two scripts before a demo to move the slots onto the demo day. On Windows
with Docker, `.\database\reset-db.ps1` does the full reset and verifies the seed counts
(7 tables, 5 doctors, 20 slots, 10 today, 3 plans, 1 clinic user).

Patients are **never inserted with SQL** — register them through the API so passwords are hashed:

```bash
curl -X POST http://localhost:5004/api/patients/register \
  -H "Content-Type: application/json" \
  -d '{"name":"Sara Ali","email":"sara@example.com","phone":"01098765432",
       "password":"secret123","insurance_plan_code":"GOLD"}'
```

Create at least three patients: no insurance, `BASIC`, and `GOLD` — plus one with
`completed_visits` above the loyalty threshold (4).

### 2. Services

One terminal per service:

```bash
cd services/appointment  && pip install -r requirements.txt && python app.py   # :5001
cd services/doctor       && pip install -r requirements.txt && python app.py   # :5002
cd services/billing      && pip install -r requirements.txt && python app.py   # :5003
cd services/patient      && pip install -r requirements.txt && python app.py   # :5004
cd services/notification && pip install -r requirements.txt && python app.py   # :5005
```

Check each one:

```bash
curl http://localhost:5001/health   # {"service": "appointment", "status": "UP"}
curl http://localhost:5002/health   # {"service": "doctor",      "status": "UP"}
curl http://localhost:5003/health   # {"service": "billing",     "status": "UP"}
curl http://localhost:5004/health   # {"service": "patient",     "status": "UP"}
curl http://localhost:5005/health   # {"service": "notification","status": "UP"}
```

### 3. Web app (without Docker)

Build the WAR and deploy it to Tomcat 10.1 with context path `/medibook`:

```bash
cd webapp
mvn clean package
# copy target/medibook.war to Tomcat's webapps/ folder, then start Tomcat
```

Alternatively open `webapp/` in NetBeans/IntelliJ/Eclipse and deploy it to Tomcat 10.x. Make sure
the services listen on the `127.0.0.1` URLs in `webapp/src/main/resources/config.properties`, then
browse to <http://localhost:8080/medibook/>.

### 4. Postman

Import `postman/medibook-4.postman_collection.json` and
`postman/medibook-4.postman_environment.json`, then select the **MediBook-4 — Local** environment.
The collection also defines the same `base_*` variables itself, so the environment is optional.

Folders: **Health, Doctor, Patient, Billing, Appointment, Notification, Happy path**. Every request
has assertions. The Appointment folder also covers the F2 reschedule success, its errors and the
unchanged invoice. The **Happy path** folder runs register → login → doctors → slots → quote → book →
invoice → notifications → cancel with its own patient, so it can be shown on its own.

Newman (same run as Postman Runner):

```bash
newman run postman/medibook-4.postman_collection.json -e postman/medibook-4.postman_environment.json
```

Expected on a freshly seeded database: **124 requests, 124 assertions, 0 failures**. The collection
books real slots, so reset the database before re-running. The 503 failure cases are manual; the
matrix is below.

### 5. Docker (full stack)

Start MySQL, all five services, and the web app with one command:

```bash
docker compose up -d --build
docker compose ps
docker compose logs -f appointment
```

The web app is built from `webapp/Dockerfile` (Maven WAR build on Tomcat 10.1) and is available at
<http://localhost:8080/medibook/>. The five services listen on the same ports (5001–5005), so
Postman works unchanged. Reset the database and re-seed with `docker compose down -v` followed by
`docker compose up -d --build`.

How it fits together:

- `Dockerfile` is one image definition for all five Python services; compose passes `SERVICE_DIR`.
- `config.py` reads `DB_HOST`, `SERVICE_HOST` and the peer URLs from environment variables.
  The defaults are the local values, so `python app.py` still works without Docker.
- `config.py` is copied into the image, so re-run `docker compose up -d --build` after editing
  it (for example when `T` changes).
- `webapp` uses its own image. Compose passes `PATIENT_SERVICE_URL`, `DOCTOR_SERVICE_URL`,
  `BILLING_SERVICE_URL`, `APPOINTMENT_SERVICE_URL`, and `NOTIFICATION_SERVICE_URL` as container
  service names; `AppConfig.serviceUrl` reads them when set and falls back to
  `config.properties` otherwise.
- `schema.sql` creates `clinic_user@'localhost'`; `docker/initdb/03-grant.sql` adds the same
  limited account for `'%'`, because a container connects from a different host than `localhost`.
  Privileges are identical: `SELECT, INSERT, UPDATE`.
- MySQL runs `schema.sql`, then `sample_data.sql`, then the grant.

---

## Phase 3 endpoints

| Endpoint | Requirement |
|---|---|
| `PUT /api/appointments/{id}/cancel` | FR-APT-04 |
| `PUT /api/appointments/{id}/complete` | FR-APT-05 |
| `GET /api/appointments?doctor_id={id}&date=YYYY-MM-DD` | FR-FEA-01 (F1) |
| `PUT /api/appointments/{id}/reschedule` | FR-FEA-03 (F2 bonus) |
| `GET /api/patients/{id}/appointments` (includes `patient_id` in the profile) | FR-PAT-05 |
| `PUT /api/billing/invoices/{appointment_id}/cancel` | FR-BIL-05 |

Notification accepts `CONFIRMED`, `CANCELLED`, `COMPLETED` and `RESCHEDULED`; reschedule sends
`RESCHEDULED` (F2 bonus). The F1 listing enriches each appointment with a `slot` object
(`slot_id`, `slot_date`, `start_time`). If both `patient_id` and `doctor_id`+`date` are sent,
`patient_id` wins (D7).

The reschedule endpoint follows the PRD §15.2 order exactly: validate, reserve the new slot,
release the old slot, update the appointment, then notify. The invoice is not touched (same
doctor and fee), and a notification failure returns `200` with `"notification": "FAILED"`.

### Reservation conflict rules

Slots are 30-minute windows (`start_time` to `start_time + 30 minutes`). `book` and `reschedule`
enforce two rules for `CONFIRMED` appointments:

- A patient cannot hold two overlapping appointments, even with different doctors. The same start
  time counts as an overlap.
- A doctor cannot have two overlapping appointments with different patients, even when the two
  slots have different `slot_id` values (for example 12:00 and 12:15).
- Adjacent windows are allowed: 11:30–12:00 and 12:00–12:30 do not overlap.

A violation returns `409 RESERVATION_CONFLICT`; the candidate slot stays `AVAILABLE`, the existing
appointment is unchanged, and (for a failed reschedule) the old slot stays `BOOKED`. The conflict
check, slot reserve, appointment write and old-slot release run under MySQL named locks for the
patient and the candidate doctor/date, so concurrent requests cannot bypass the check. A race for the
same slot still returns `409 SLOT_NOT_AVAILABLE` from the Doctor service.

## Failure handling (PRD §16.6)

Verified on the local Docker stack by stopping one service at a time.

| Stopped service | Book | Cancel | Complete | Reschedule | F1 (doctor+date) | Patient `/appointments` | Notification `/send` |
|---|---|---|---|---|---|---|---|
| **Billing 5003** | `503` + compensation: slot `AVAILABLE`, appointment `CANCELLED`, no invoice | `200` (invoice stays `ISSUED`, D3) | `200` | `200` (invoice unchanged) | `200` | `200` | `503` (`CONFIRMED` needs the invoice) |
| **Doctor 5002** | `503`, no appointment | `200` (slot release fails and is logged) | `200` | `503` | `503` | `200` | `503` |
| **Patient 5004** | `503`, no appointment | `200` | `503`, appointment stays `CONFIRMED`, no visit added | `200` + `"notification": "FAILED"` (Notification also needs Patient) | `200` | service down (unreachable) | `503` |
| **Appointment 5001** | n/a | n/a | n/a | n/a | n/a | `503` | `503` |
| **Notification 5005** | `201` + `"notification": "FAILED"`; slot `BOOKED`, appointment `CONFIRMED`, invoice `ISSUED` | `200` (no log rows) | `200` (no log rows, visit added) | `200` + `"notification": "FAILED"` (no log rows) | `200` | `200` | service down (unreachable) |

Web pages use the same rule: a dead dependency is rendered through `error.jsp` with the service's
message or `WebUtil.UNAVAILABLE`, never a stack trace (FR-WEB-10).

Compensation and best-effort rules implemented:

- **Book, Billing failure:** release the slot, set the appointment `CANCELLED`, no invoice; return `503` (PRD §16.5).
- **Book, Notification failure:** booking stands; return `201` with `"notification": "FAILED"`.
- **Cancel:** the committed `CANCELLED` status is the source of truth; slot release, invoice cancel and `CANCELLED` notification are best effort (PRD §16.2, D3). If Billing is down the invoice stays `ISSUED`; if Doctor is down the release is logged and the slot stays `BOOKED`.
- **Complete:** Patient `PUT /visits` is called **before** committing `COMPLETED` (D2). Patient down → `503`, appointment stays `CONFIRMED`. If the appointment update itself fails after the visit call, the error is logged.
- **Reschedule:** new slot reserved → old slot released → appointment updated → `RESCHEDULED` notification. If the appointment update fails, the new slot is released and the old slot re-reserved (best effort, logged). If releasing the old slot fails, the new slot is released and the old slot stays `BOOKED`; the appointment is unchanged. Notification failure is tolerated (`"notification": "FAILED"`).

## Demo accounts

`database/seed-demo-patients.ps1` creates four patients through the Patient API (no SQL inserts,
PRD §7.3). Password for all four: `demo1234`.

| Email | Insurance | Visits | Use |
|---|---|---|---|
| `demo.none@medibook.local` | none | 0 | no insurance |
| `demo.basic@medibook.local` | BASIC | 0 | 50% cover, capped |
| `demo.gold@medibook.local` | GOLD | 3 | below loyalty threshold (4) |
| `demo.gold5@medibook.local` | GOLD | 5 | above threshold, loyalty discount |

Re-running the script tops up visits to the target if needed.

## Phase 3 demo script

1. Fresh database and demo accounts (Windows, Docker Desktop):

   ```powershell
   .\database\reset-db.ps1
   docker compose up -d --build
   .\database\seed-demo-patients.ps1
   ```

   Check that all five `http://localhost:500X/health` endpoints show `"status": "UP"`.
   Open the web app at `http://localhost:8080/medibook/`.

2. Price check: `demo.gold` (3 visits) with Dr. Mona Khaled (600.00) → **144.00** total (no loyalty
   discount yet, 80% insurance). `demo.gold5` (5 visits) with Dr. Mona Khaled → **132.00** total
   (60.00 loyalty discount).
3. Browser at `http://localhost:8080/medibook/`:
   - Sign in as `demo.gold@medibook.local` / `demo1234`.
   - Choose Dr. Mona Khaled, pick a free slot, see the price breakdown (144.00), book.
   - The confirmation page shows the appointment number, doctor/room, date/time, total and
     notification status.
   - **My appointments** lists the booking as `CONFIRMED`; click **Cancel** → the status becomes
     `CANCELLED` and the slot reappears on the doctor's slots page.
   - Book the released slot again. Open the **Doctor dashboard**, choose Dr. Mona Khaled and
     today's date: the appointment appears with the patient name; click **Mark completed**.
   - The patient profile now shows `completed_visits = 4`; a new quote for Dr. Mona Khaled shows
     **132.00** (loyalty threshold reached).
4. Reschedule (F2 bonus): in **My appointments**, click **Reschedule** on a `CONFIRMED`
   appointment, choose another available time with the same doctor, and confirm. Back on
   **My appointments** the new date/time is shown, the old slot reappears on the doctor's slots
   page, the new slot disappears, the invoice total is unchanged, and the Notification console
   prints `RESCHEDULED` (2 log rows). The same flow is covered by the Appointment folder's
   reschedule requests in Postman, or directly with
   `PUT /api/appointments/{id}/reschedule` and `{"new_slot_id": N}`.
5. Notification console (`docker compose logs -f notification`): a booking prints EMAIL + SMS with
   `MediBook-4`; cancel prints `CANCELLED`; complete prints `COMPLETED`; reschedule prints
   `RESCHEDULED`. Each successful send inserts exactly **2** rows (`EMAIL`, `SMS`) in
   `notification_log`.
6. Postman/Newman: run the Happy path folder or the whole collection (124 requests, 124 assertions).
7. Failure demo: `docker compose stop billing`, then try to book a slot → friendly `503` page and
   the slot stays `AVAILABLE` (the appointment row is `CANCELLED` with no invoice). Restart with
   `docker compose start billing`; see the [failure handling table](#failure-handling-prd-166) for
   the other services.
8. Reset again before the real presentation so the demo starts clean.

## Design decisions and known limitations

- **D2:** Complete calls Patient `/visits` before committing `COMPLETED`.
- **D3:** Cancel commits `CANCELLED` first; slot release, invoice cancel and notification are best effort.
- **D5 / §14.6:** Appointment lists return canonical objects; the JSP enriches with doctor/slot/patient per row. The F1 endpoint returns a `slot` object (FR-FEA-01).
- **D7:** If both `patient_id` and `doctor_id`+`date` are sent to `GET /api/appointments`, `patient_id` wins.
- **D9:** Rescheduling to the current slot returns `400 VALIDATION_ERROR`.
- **Reservation conflicts:** a patient (across doctors) and a doctor (across patients) may each hold at most one `CONFIRMED` appointment per 30-minute window. `book` and `reschedule` return `409 RESERVATION_CONFLICT`; the check is serialized with MySQL `GET_LOCK` per patient and per doctor/date so concurrent requests cannot create overlapping appointments.
- **D10:** `CANCELLED`, `COMPLETED` and `RESCHEDULED` notifications keep the two-line EMAIL/SMS shape and omit the amount; `CONFIRMED` includes the invoice total.
- **F2 reschedule (bonus):** `PUT /api/appointments/{id}/reschedule` is implemented with the PRD §15.2 order, Postman coverage and the failure matrix. The invoice is unchanged and notification failure is tolerated. The UI flow is implemented too: **Reschedule** on `my-appointments.jsp` → `slots.jsp?doctor_id=X&reschedule=appointment_id` → confirm → `RescheduleServlet` → back to My appointments (FR-FEA-04 / FR-WEB-08).
- **Doctor down during cancel:** the appointment becomes `CANCELLED` but its slot release is logged and the slot stays `BOOKED` until Doctor is available.
- **Billing down during cancel:** the appointment becomes `CANCELLED` but the invoice stays `ISSUED` (D3).
- **Patient visit call succeeded but appointment save failed:** a visit can be counted without `COMPLETED`; the error is logged. The normal path commits after a successful visit call.
- **Demo scale:** the JSP may make up to N+1 Doctor/Patient calls per page; acceptable for ≤20 rows (§14.6).

---

## Ground rules

1. A service runs SQL only on its own tables; other data comes over HTTP.
2. JSON everywhere — money 2 decimals, dates `YYYY-MM-DD`, times `HH:MM`.
3. One error format: `{"error": {"code": "...", "message": "..."}}` with the correct status.
4. `GET /health` on every service.
5. Inter-service calls use `timeout=3`; a dead dependency returns `503`, never an HTML error page.
6. No URLs, ports or credentials outside `config.py` / `config.properties`.
7. Parameterized SQL only.
8. Passwords hashed, never returned.

---

## Phases

| Phase | Window | Deadline | Scope |
|---|---|---|---|
| 1 — Foundations | 22 Nov – 6 Dec | Sun 6 Dec | Database, Doctor, Patient, Billing plans, `/health`, JSP register/login/index/slots |
| 2 — Booking | 7 – 14 Dec | Mon 14 Dec | Billing quote + invoices, Appointment book, Notification, JSP book/confirmation, Postman |
| 3 — Full system | 15 – 18 Dec | Fri 18 Dec | Cancel/complete, compensation + 503, my-appointments/error, doctor dashboard, README; reschedule is optional bonus |
| Discussion | 19 – 24 Dec | team slot | Live demo + individual questions |

Every phase is submitted as a public repo link plus `medibook-4-phaseN.zip`.

Acceptance gates, the 503 matrix, and all design decisions are in
[`docs/PRD.md`](docs/PRD.md) §16, §19 and §23.
