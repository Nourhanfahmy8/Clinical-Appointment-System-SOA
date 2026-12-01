"""Notification Service — port 5005 (Phase 1: health + message templates)."""

import logging

from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

import config

app = Flask(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

# HTTP status -> error code, for anything Flask raises itself (PRD 8.2)
HTTP_ERROR_CODES = {
    400: "VALIDATION_ERROR",
    401: "INVALID_CREDENTIALS",
    404: "NOT_FOUND",
    405: "VALIDATION_ERROR",
    409: "INVALID_STATUS",
}


def error(code, message, status):
    """The project's single error shape."""
    return jsonify({"error": {"code": code, "message": message}}), status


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
            f"{slot_date} at {start_time}, room {room}. Amount due: {float(total_amount):.2f} EGP."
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
            f"Pay {float(total_amount):.2f} EGP."
        )

    return (
        f"SMS TO: {patient_phone} | {config.CLINIC_NAME}: "
        f"Appt #{appointment_id} {status_word} {slot_date} {start_time}."
    )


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