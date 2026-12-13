"""MediBook Appointment Service — booking and appointment reads (PRD 12, 16.1)."""

import logging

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

APPOINTMENT_COLUMNS = (
    "appointment_id, patient_id, doctor_id, slot_id, reason, status, "
    "created_at, updated_at"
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

def iso(value):
    return value.strftime("%Y-%m-%dT%H:%M:%S") if value else None


def appointment_json(row):
    return {
        "appointment_id": row["appointment_id"],
        "patient_id": row["patient_id"],
        "doctor_id": row["doctor_id"],
        "slot_id": row["slot_id"],
        "reason": row["reason"],
        "status": row["status"],
        "created_at": iso(row["created_at"]),
        "updated_at": iso(row["updated_at"]),
    }


def find_appointment(appointment_id):
    conn = get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(f"SELECT {APPOINTMENT_COLUMNS} FROM appointments "
                    "WHERE appointment_id=%s", (appointment_id,))
        row = cur.fetchone()
        cur.close()
        return row
    finally:
        conn.close()


def insert_appointment(patient_id, doctor_id, slot_id, reason):
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO appointments (patient_id, doctor_id, slot_id, reason, status) "
            "VALUES (%s, %s, %s, %s, 'CONFIRMED')",
            (patient_id, doctor_id, slot_id, reason),
        )
        conn.commit()
        appointment_id = cur.lastrowid
        cur.close()
        return appointment_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def release_slot(slot_id):
    """Best effort: never mask the original failure during compensation."""
    try:
        request_json("Doctor", "PUT",
                     f"{config.DOCTOR_URL}/api/slots/{slot_id}/release")
    except ApiError:
        app.logger.warning("compensation: could not release slot %s", slot_id)


def compensate(appointment_id, slot_id):
    """Undo a booking that could not be invoiced (PRD 16.1 step 6)."""
    conn = None
    try:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("UPDATE appointments SET status='CANCELLED' "
                    "WHERE appointment_id=%s", (appointment_id,))
        conn.commit()
        cur.close()
    except mysql.connector.Error:
        app.logger.exception("compensation: could not cancel appointment %s",
                             appointment_id)
    finally:
        if conn is not None:
            conn.close()
    release_slot(slot_id)


# --- endpoints -------------------------------------------------------------

@app.post("/api/appointments/book")
def book_appointment():
    data = read_json_body()
    patient_id = positive_id(data, "patient_id")
    doctor_id = positive_id(data, "doctor_id")
    slot_id = positive_id(data, "slot_id")

    reason = data.get("reason")
    if not isinstance(reason, str):
        raise ApiError("VALIDATION_ERROR", "reason is required", 400)
    if len(reason) > 255:
        raise ApiError("VALIDATION_ERROR", "reason must be at most 255 characters", 400)

    # Step 2: patient must exist
    fetch_json("Patient", f"{config.PATIENT_URL}/api/patients/{patient_id}",
               f"Patient {patient_id}")

    # Step 3: slot must exist and belong to the requested doctor
    slot = fetch_json("Doctor", f"{config.DOCTOR_URL}/api/slots/{slot_id}",
                      f"Slot {slot_id}")
    if slot.get("doctor_id") != doctor_id:
        raise ApiError("VALIDATION_ERROR",
                       f"Slot {slot_id} does not belong to doctor {doctor_id}", 400)

    # Read the doctor before reserving, so a failure here needs no compensation
    doctor = fetch_json("Doctor", f"{config.DOCTOR_URL}/api/doctors/{doctor_id}",
                        f"Doctor {doctor_id}")

    # Step 4: reserve the slot (atomic in the Doctor service)
    status_code, _ = request_json("Doctor", "PUT",
                                  f"{config.DOCTOR_URL}/api/slots/{slot_id}/reserve")
    if status_code == 404:
        raise ApiError("NOT_FOUND", f"Slot {slot_id} not found", 404)
    if status_code == 409:
        raise ApiError("SLOT_NOT_AVAILABLE",
                       f"Slot {slot_id} is already booked", 409)
    if status_code != 200:
        raise ApiError("SERVICE_UNAVAILABLE", "Doctor Service is unavailable", 503)

    # Step 5: persist the appointment and commit before any service calls it back
    try:
        appointment_id = insert_appointment(patient_id, doctor_id, slot_id, reason)
    except Exception:
        app.logger.exception("could not save appointment")
        release_slot(slot_id)
        raise ApiError("INTERNAL_ERROR", "Could not save the appointment", 500)

    # Step 6: issue the invoice; on any failure release the slot and cancel
    try:
        status_code, invoice = request_json(
            "Billing", "POST", f"{config.BILLING_URL}/api/billing/invoices",
            {"appointment_id": appointment_id,
             "patient_id": patient_id,
             "doctor_id": doctor_id},
        )
    except ApiError:
        compensate(appointment_id, slot_id)
        raise

    if status_code != 201 or not isinstance(invoice, dict):
        compensate(appointment_id, slot_id)
        raise ApiError("SERVICE_UNAVAILABLE", "Billing Service is unavailable", 503)

    try:
        invoice_part = {
            "total": float(invoice["total"]),
            "insurance_covered": float(invoice["insurance_covered"]),
            "booking_fee": float(invoice["booking_fee"]),
        }
    except (KeyError, TypeError, ValueError):
        compensate(appointment_id, slot_id)
        raise ApiError("SERVICE_UNAVAILABLE",
                       "Billing Service returned an invalid response", 503)

    # Step 7: notification failure must not fail the booking
    notification = "FAILED"
    try:
        status_code, _ = request_json(
            "Notification", "POST",
            f"{config.NOTIFICATION_URL}/api/notifications/send",
            {"appointment_id": appointment_id, "type": "CONFIRMED"},
        )
        if status_code == 201:
            notification = "SENT"
    except ApiError:
        app.logger.warning("booking %s: notification service unavailable",
                           appointment_id)

    # Step 8
    return jsonify({
        "appointment_id": appointment_id,
        "status": "CONFIRMED",
        "doctor": {
            "doctor_id": doctor_id,
            "name": doctor.get("name"),
            "room": doctor.get("room"),
        },
        "slot": {
            "slot_id": slot_id,
            "slot_date": slot.get("slot_date"),
            "start_time": slot.get("start_time"),
        },
        "invoice": invoice_part,
        "notification": notification,
    }), 201


@app.get("/api/appointments/<appointment_id>")
def get_appointment(appointment_id):
    appointment_id = path_id(appointment_id, "appointment_id")
    row = find_appointment(appointment_id)
    if row is None:
        return error("NOT_FOUND", f"Appointment {appointment_id} not found", 404)
    return jsonify(appointment_json(row))


@app.get("/api/appointments")
def list_appointments():
    raw = request.args.get("patient_id")
    if raw is None:
        raise ApiError("VALIDATION_ERROR", "patient_id is required", 400)
    patient_id = path_id(raw, "patient_id")

    conn = get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(f"SELECT {APPOINTMENT_COLUMNS} FROM appointments "
                    "WHERE patient_id=%s ORDER BY created_at DESC, appointment_id DESC",
                    (patient_id,))
        rows = cur.fetchall()
        cur.close()
        return jsonify([appointment_json(row) for row in rows])
    finally:
        conn.close()


@app.get("/health")
def health():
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
