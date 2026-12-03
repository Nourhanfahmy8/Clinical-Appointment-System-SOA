# MediBook Phase 1 — File Guide

This guide describes the files in the repository and the request path used when a patient creates
an account or signs in.

## Project-level files

| File | Responsibility |
|---|---|
| `README.md` | Project overview, quick start, and phase status. |
| `docs/PRD.md` | Full project requirements, API contracts, phase plan, and acceptance criteria. Treat it as the project specification; the user's requested implementation and cleanup scope is in the chat. |
| `.gitignore` | Keeps generated builds, local environments, and private local configuration out of version control. |
| `.dockerignore` | Prevents irrelevant files from being copied into service images. |
| `Dockerfile` | Builds one reusable Python image for a service, selected with `SERVICE_DIR`. |
| `docker-compose.yml` | Starts MySQL and the five Python services together and connects them on the local ports. |
| `database/schema.sql` | Creates `clinic_system`, its seven tables, and the limited app database user. |
| `database/sample_data.sql` | Adds the sample doctors, appointment slots, and insurance plans. It does not create patients. |
| `docker/initdb/03-grant.sql` | Gives the Docker-hosted services the same limited database access as local services. |
| `postman/.gitkeep` | Keeps the currently empty Postman folder in the repository; the collection is planned for a later phase. |
| `webapp/.gitkeep` | Keeps the Java web app folder present even in tools that ignore empty folders. |

## Java web app

| File | Responsibility |
|---|---|
| `webapp/pom.xml` | Maven project settings, Java version, dependencies, and WAR packaging. |
| `webapp/src/main/resources/config.properties` | Team number and URLs used by the web app to reach the services. |
| `webapp/src/main/java/com/medibook/util/ApiClient.java` | Sends timed JSON GET and POST requests from Java to the Flask services. |
| `webapp/src/main/java/com/medibook/util/AppConfig.java` | Loads `config.properties` and provides the clinic name. |
| `webapp/src/main/java/com/medibook/util/WebUtil.java` | Checks the patient session and displays friendly service errors. |
| `webapp/src/main/java/com/medibook/servlet/RegisterServlet.java` | Shows the registration form, sends its data to the Patient API, and reports validation errors. |
| `webapp/src/main/java/com/medibook/servlet/LoginServlet.java` | Sends credentials to the Patient API and starts a patient session on success. |
| `webapp/src/main/java/com/medibook/servlet/LogoutServlet.java` | Ends the patient session. |
| `webapp/src/main/java/com/medibook/servlet/DoctorServlet.java` | Loads doctors and specialties for the signed-in patient. |
| `webapp/src/main/java/com/medibook/servlet/SlotServlet.java` | Loads a selected doctor's available slots. |
| `webapp/src/main/java/com/medibook/model/Doctor.java` | Holds doctor data returned by the Doctor service. |
| `webapp/src/main/java/com/medibook/model/Slot.java` | Holds slot data returned by the Doctor service. |
| `webapp/src/main/webapp/login.jsp` | Patient sign-in page. |
| `webapp/src/main/webapp/register.jsp` | Patient registration page with optional insurance selection. |
| `webapp/src/main/webapp/index.jsp` | Doctor list and specialty filter. |
| `webapp/src/main/webapp/slots.jsp` | Available slot list for a selected doctor. |
| `webapp/src/main/webapp/error.jsp` | Friendly page for service and request errors. |

## Python services

Each service has three files. `app.py` defines its HTTP endpoints and service-owned database work;
`config.py` holds its port, database connection, team values, and any peer service URLs;
`requirements.txt` lists the Python packages needed to run it.

| Folder | Responsibility |
|---|---|
| `services/patient/` | Patient registration, password hashing, login verification, and patient data. |
| `services/doctor/` | Doctor list and schedule/slot data. |
| `services/billing/` | Insurance plan lookup (later phases add price quotes and invoices). |
| `services/appointment/` | Appointment API (expanded in later phases). |
| `services/notification/` | Notification API and log (expanded in later phases). |

## What happens during register and login

1. The browser submits the form to the Java `RegisterServlet` or `LoginServlet`.
2. `ApiClient` sends JSON to `services/patient/app.py` at `http://localhost:5004`.
3. For registration, the Patient service validates fields, checks an optional insurance plan with
   Billing, hashes the password, and stores the patient. The password itself is not stored or sent
   back to the browser.
4. For login, the Patient service compares the supplied password with its stored hash. A successful
   response contains the patient's ID and name; Java stores these in the web session.
5. `DoctorServlet` and `SlotServlet` require that session. The sign-out button calls
   `LogoutServlet`, which invalidates it.

## Run and try it

Use the Windows quick start in the main README. Once the API services and Tomcat are running:

1. Open `http://localhost:8080/medibook/`.
2. Choose **Create an account** and enter a name, email, 11-digit Egyptian mobile number beginning
   with `01`, and a password of at least 6 characters. Select an insurance plan or choose none.
3. Sign in with that email and password. The doctors page should appear.
4. Open a doctor to view the available slots. Sign out and verify that `/doctors` sends you back to
   sign-in.

If registration reports a service error, check `docker compose ps` and
`docker compose logs -f patient billing`. A patient's password is hashed in the database; if the
database already has the same email, register with another email or reset the local demo database.
