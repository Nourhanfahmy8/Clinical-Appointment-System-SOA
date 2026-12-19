"""MediBook Notification Service — port 5005 (PRD 13, FR-NOT-01/02)."""

import logging
from decimal import Decimal, ROUND_HALF_UP

import mysql.connector
import requests
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

import config

app = Flask(__name__)
app.json.sort_keys = False
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

# HTTP status -> error code, for anything Flask raises itself (PRD 8.2)
HTTP_ERROR_CODES = {
    400: "VALIDATION_ERROR",
    401: "INVALID_CREDENTIALS",
    404: "NOT_FOUND",
    405: "VALIDATION_ERROR",
    409: "INVALID_STATUS",
}

NOTIFICATION_TYPES = ("CONFIRMED", "CANCELLED", "COMPLETED", "RESCHEDULED")

LOG_COLUMNS = (
    "notification_id, appointment_id, patient_id, channel, type, message, sent_at"
)


def error(code, message, status):
    """The project's single error shape."""
    return jsonify({"error": {"code": code, "message": message}}), status


class ApiError(Exception):
    """A failure that already knows its §8.2 code and HTTP status."""

    def __init__(self, code, message, status):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


@app.errorhandler(ApiError)
def handle_api_error(exc):
    return error(exc.code, exc.message, exc.status)


def get_conn():
    """Open a connection to the service's own database (config.py holds the settings)."""
    return mysql.connector.connect(**config.DB)


# --- formatting ------------------------------------------------------------

def money(value):
    """PRD Appendix D: Decimal, ROUND_HALF_UP, always two decimals."""
    amount = Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"{amount:.2f}"


def date_text(value):
    return str(value)[:10] if value else "N/A"


def time_text(value):
    # Doctor returns "10:30"; accept "10:30:00" too
    return str(value)[:5] if value else "N/A"


def timestamp_text(value):
    return value.strftime("%Y-%m-%dT%H:%M:%S") if value else None


def format_email_notification(
    notif_type,
    appointment_id,
    patient_name,
    patient_email,
    doctor_name,
    slot_date,
    start_time,
    room,
    total_amount=None,
):
    """Build EMAIL console/log text using config.CLINIC_NAME (derived from T)."""
    first_name = patient_name.strip().split()[0] if patient_name.strip() else "Patient"
    status_word = notif_type.lower()
    subject = f"[{config.CLINIC_NAME}] Appointment #{appointment_id} {status_word}"

    if notif_type == "CONFIRMED" and total_amount is not None:
        body = (
            f"Dear {first_name}, your appointment with {doctor_name} is on "
            f"{slot_date} at {start_time}, room {room}. Amount due: {money(total_amount)} EGP."
        )
    else:
        body = (
            f"Dear {first_name}, your appointment #{appointment_id} with {doctor_name} "
            f"on {slot_date} at {start_time} (room {room}) is now {status_word}."
        )

    return f"EMAIL TO: {patient_email}\nSubject: {subject}\nBody: {body}"


def format_sms_notification(
    notif_type,
    appointment_id,
    patient_phone,
    slot_date,
    start_time,
    total_amount=None,
):
    """Build SMS console/log text using config.CLINIC_NAME (derived from T)."""
    status_word = notif_type.lower()

    if notif_type == "CONFIRMED" and total_amount is not None:
        return (
            f"SMS TO: {patient_phone} | {config.CLINIC_NAME}: "
            f"Appt #{appointment_id} {status_word} {slot_date} {start_time}. "
            f"Pay {money(total_amount)} EGP."
        )

    return (
        f"SMS TO: {patient_phone} | {config.CLINIC_NAME}: "
        f"Appt #{appointment_id} {status_word} {slot_date} {start_time}."
    )


# --- request parsing -------------------------------------------------------

def read_json_body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError("VALIDATION_ERROR", "Request body must be JSON", 400)
    return data


def positive_id(data, key):
    value = data.get(key)
    if isinstance(value, bool):
        value = None
    if isinstance(value, str) and value.isascii() and value.isdigit():
        value = int(value)
    if not isinstance(value, int) or value <= 0:
        raise ApiError("VALIDATION_ERROR", f"{key} must be a positive integer", 400)
    return value


def path_id(raw, name):
    if not (raw.isascii() and raw.isdigit()) or int(raw) <= 0:
        raise ApiError("VALIDATION_ERROR", f"{name} must be a positive integer", 400)
    return int(raw)


def notification_type(data):
    value = data.get("type")
    if not isinstance(value, str) or value.strip().upper() not in NOTIFICATION_TYPES:
        raise ApiError(
            "VALIDATION_ERROR",
            "type must be one of " + ", ".join(NOTIFICATION_TYPES),
            400,
        )
    return value.strip().upper()


def peer_id(value):
    """Ids inside a peer response are the service's problem, not the client's."""
    if isinstance(value, str) and value.isascii() and value.isdigit():
        value = int(value)
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ApiError("SERVICE_UNAVAILABLE",
                       "Appointment Service returned an invalid response", 503)
    return value


# --- service calls ---------------------------------------------------------

def request_json(service, method, url, payload=None):
    """Call another service; a transport failure is always a 503."""
    try:
        response = requests.request(method, url, json=payload,
                                    timeout=config.HTTP_TIMEOUT)
    except requests.exceptions.RequestException:
        raise ApiError("SERVICE_UNAVAILABLE", f"{service} Service is unavailable", 503)

    try:
        body = response.json()
    except ValueError:
        body = None
    return response.status_code, body


def fetch_json(service, url, what):
    status_code, body = request_json(service, "GET", url)
    if status_code == 404:
        raise ApiError("NOT_FOUND", f"{what} not found", 404)
    if status_code != 200:
        raise ApiError("SERVICE_UNAVAILABLE", f"{service} Service is unavailable", 503)
    if not isinstance(body, dict):
        raise ApiError("SERVICE_UNAVAILABLE",
                       f"{service} Service returned an invalid response", 503)
    return body


# --- database helpers ------------------------------------------------------

def notification_json(row):
    return {
        "notification_id": row["notification_id"],
        "appointment_id": row["appointment_id"],
        "patient_id": row["patient_id"],
        "channel": row["channel"],
        "type": row["type"],
        "message": row["message"],
        "sent_at": timestamp_text(row["sent_at"]),
    }


def log_notification(appointment_id, patient_id, notif_type,
                     email_message, sms_message):
    """Insert EMAIL + SMS in one transaction: either 2 rows or none."""
    conn = None
    try:
        conn = get_conn()
        cur = conn.cursor()
        cur.executemany(
            "INSERT INTO notification_log "
            "(appointment_id, patient_id, channel, type, message) "
            "VALUES (%s, %s, %s, %s, %s)",
            [
                (appointment_id, patient_id, "EMAIL", notif_type, email_message),
                (appointment_id, patient_id, "SMS", notif_type, sms_message),
            ],
        )
        conn.commit()
        cur.close()
        return 2
    except mysql.connector.Error:
        if conn is not None:
            conn.rollback()
        app.logger.exception("could not log notification for appointment %s",
                             appointment_id)
        raise ApiError("INTERNAL_ERROR", "Could not log the notification", 500)
    finally:
        if conn is not None:
            conn.close()


# --- endpoints -------------------------------------------------------------

@app.post("/api/notifications/send")
def send_notification():
    """Build and log the EMAIL and SMS notification for an appointment event."""
    data = read_json_body()
    appointment_id = positive_id(data, "appointment_id")
    notif_type = notification_type(data)

    # Steps 1-3: appointment, patient, doctor and slot
    appointment = fetch_json(
        "Appointment",
        f"{config.APPOINTMENT_URL}/api/appointments/{appointment_id}",
        f"Appointment {appointment_id}",
    )
    patient_id = peer_id(appointment.get("patient_id"))
    doctor_id = peer_id(appointment.get("doctor_id"))
    slot_id = peer_id(appointment.get("slot_id"))

    patient = fetch_json(
        "Patient", f"{config.PATIENT_URL}/api/patients/{patient_id}",
        f"Patient {patient_id}",
    )
    doctor = fetch_json(
        "Doctor", f"{config.DOCTOR_URL}/api/doctors/{doctor_id}",
        f"Doctor {doctor_id}",
    )
    slot = fetch_json(
        "Doctor", f"{config.DOCTOR_URL}/api/slots/{slot_id}",
        f"Slot {slot_id}",
    )

    # Step 4: only CONFIRMED needs the invoice total
    total_amount = None
    if notif_type == "CONFIRMED":
        invoice = fetch_json(
            "Billing",
            f"{config.BILLING_URL}/api/billing/invoices/{appointment_id}",
            f"Invoice for appointment {appointment_id}",
        )
        total_amount = invoice.get("total")
        if total_amount is None:
            raise ApiError("SERVICE_UNAVAILABLE",
                           "Billing Service returned an invalid response", 503)

    patient_name = str(patient.get("name") or "")
    patient_email = str(patient.get("email") or "")
    patient_phone = str(patient.get("phone") or "")
    doctor_name = str(doctor.get("name") or "Doctor")
    room = str(doctor.get("room") or "N/A")
    slot_date = date_text(slot.get("slot_date"))
    start_time = time_text(slot.get("start_time"))

    email_message = format_email_notification(
        notif_type, appointment_id, patient_name, patient_email, doctor_name,
        slot_date, start_time, room, total_amount,
    )
    sms_message = format_sms_notification(
        notif_type, appointment_id, patient_phone, slot_date, start_time,
        total_amount,
    )

    # Step 5: console first, then exactly two log rows
    print(email_message, flush=True)
    print(sms_message, flush=True)

    logged = log_notification(appointment_id, patient_id, notif_type,
                              email_message, sms_message)
    return jsonify({"logged": logged}), 201


@app.get("/api/notifications")
def list_notifications():
    """List notification log rows for a patient."""
    raw = request.args.get("patient_id")
    if raw is None:
        raise ApiError("VALIDATION_ERROR", "patient_id is required", 400)
    patient_id = path_id(raw, "patient_id")

    conn = get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(
            f"SELECT {LOG_COLUMNS} FROM notification_log "
            "WHERE patient_id=%s ORDER BY sent_at DESC, notification_id DESC",
            (patient_id,),
        )
        rows = cur.fetchall()
        cur.close()
        return jsonify([notification_json(row) for row in rows])
    finally:
        conn.close()


@app.get("/health")
def health():
    """Report service liveness."""
    return jsonify({"service": config.SERVICE_NAME, "status": "UP"})


@app.errorhandler(Exception)
def handle_unexpected(exc):
    """Never answer with an HTML error page (PRD ground rule 5)."""
    if isinstance(exc, HTTPException):
        code = HTTP_ERROR_CODES.get(exc.code, "INTERNAL_ERROR")
        return error(code, exc.description, exc.code)

    app.logger.exception("unhandled error")
    return error("INTERNAL_ERROR", "Unexpected server error", 500)


if __name__ == "__main__":
    # 127.0.0.1 locally; Docker sets SERVICE_HOST=0.0.0.0 so the port is reachable.
    app.run(host=config.SERVICE_HOST, port=config.SERVICE_PORT)
