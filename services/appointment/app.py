"""MediBook Appointment Service — booking, reschedule, cancel, complete and reads (PRD 12, 16)."""

import contextlib
import datetime
import logging
import re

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


def release_slot_checked(slot_id):
    """Release a slot and report whether it worked (reschedule needs the answer)."""
    try:
        status_code, _ = request_json(
            "Doctor", "PUT",
            f"{config.DOCTOR_URL}/api/slots/{slot_id}/release",
        )
        if status_code == 200:
            return True
        app.logger.warning("could not release slot %s: HTTP %s", slot_id, status_code)
    except ApiError:
        app.logger.warning("could not release slot %s: Doctor Service is unavailable",
                           slot_id)
    return False


def reserve_slot_checked(slot_id):
    """Reserve a slot again when a reschedule has to be rolled back."""
    try:
        status_code, _ = request_json(
            "Doctor", "PUT",
            f"{config.DOCTOR_URL}/api/slots/{slot_id}/reserve",
        )
        if status_code == 200:
            return True
        app.logger.error("could not restore slot %s: HTTP %s", slot_id, status_code)
    except ApiError:
        app.logger.error("could not restore slot %s: Doctor Service is unavailable",
                         slot_id)
    return False


def compensate(appointment_id, slot_id):
    """Undo a booking that could not be invoiced (PRD 16.1 step 6)."""
    # Billing may have committed the invoice before failing (timeout or a
    # malformed response), so cancel it best-effort before undoing the rest.
    cancel_invoice(appointment_id)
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


def cancel_invoice(appointment_id):
    """Best effort: cancellation stands even if Billing is down (PRD 16.2, D3)."""
    try:
        status_code, _ = request_json(
            "Billing", "PUT",
            f"{config.BILLING_URL}/api/billing/invoices/{appointment_id}/cancel",
        )
        if status_code not in (200, 404, 409):
            app.logger.warning("could not cancel invoice for appointment %s: HTTP %s",
                               appointment_id, status_code)
    except ApiError:
        app.logger.warning("could not cancel invoice for appointment %s", appointment_id)


def notify(appointment_id, notif_type):
    """Best effort; returns SENT/FAILED so reschedule can report the outcome."""
    try:
        status_code, _ = request_json(
            "Notification", "POST",
            f"{config.NOTIFICATION_URL}/api/notifications/send",
            {"appointment_id": appointment_id, "type": notif_type},
        )
        if status_code == 201:
            return "SENT"
        app.logger.warning("notification %s for appointment %s: HTTP %s",
                           notif_type, appointment_id, status_code)
    except ApiError:
        app.logger.warning("notification %s for appointment %s failed",
                           notif_type, appointment_id)
    return "FAILED"


def parse_slot_date(raw):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
        raise ApiError("VALIDATION_ERROR", "date must be YYYY-MM-DD", 400)
    try:
        datetime.datetime.strptime(raw, "%Y-%m-%d")
    except ValueError:
        raise ApiError("VALIDATION_ERROR", "date must be a real date", 400)
    return raw


# --- reservation conflicts -------------------------------------------------

def slot_window(slot):
    """Return (slot_date, start_minute, end_minute) for a 30-minute slot."""
    date_raw = slot.get("slot_date") if isinstance(slot, dict) else None
    time_raw = slot.get("start_time") if isinstance(slot, dict) else None
    invalid = ApiError("SERVICE_UNAVAILABLE",
                       "Doctor Service returned an invalid response", 503)
    if (not isinstance(date_raw, str)
            or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date_raw)
            or not isinstance(time_raw, str)):
        raise invalid
    try:
        datetime.datetime.strptime(date_raw, "%Y-%m-%d")
    except ValueError:
        raise invalid
    match = re.fullmatch(r"(\d{2}):(\d{2})(?::(\d{2}))?", time_raw)
    if match is None:
        raise invalid
    hour, minute, second = (int(part or 0) for part in match.groups())
    if hour > 23 or minute > 59 or second > 59:
        raise invalid
    start = hour * 60 + minute
    return date_raw, start, start + config.SLOT_DURATION_MINUTES


def windows_overlap(first, second):
    """Half-open 30-minute windows overlap only on the same date."""
    return (first[0] == second[0]
            and first[1] < second[2]
            and second[1] < first[2])


@contextlib.contextmanager
def reservation_locks(patient_id, doctor_id, slot_date):
    """Serialize conflict check + reserve + save per doctor/date and patient."""
    names = sorted({
        f"medibook:doctor:{doctor_id}:{slot_date}",
        f"medibook:patient:{patient_id}",
    })
    conn = get_conn()
    acquired = []
    try:
        cur = conn.cursor()
        try:
            for name in names:
                cur.execute("SELECT GET_LOCK(%s, %s)",
                            (name, config.LOCK_TIMEOUT))
                row = cur.fetchone()
                if row is None or row[0] != 1:
                    raise ApiError("SERVICE_UNAVAILABLE",
                                   "The booking system is busy, please try again",
                                   503)
                acquired.append(name)
        finally:
            cur.close()
        yield
    finally:
        try:
            if acquired:
                cur = conn.cursor()
                try:
                    for name in reversed(acquired):
                        cur.execute("SELECT RELEASE_LOCK(%s)", (name,))
                finally:
                    cur.close()
        except mysql.connector.Error:
            app.logger.warning("could not release reservation locks")
        finally:
            conn.close()


def check_reservation_conflicts(patient_id, doctor_id, candidate_slot,
                                exclude_appointment_id=None):
    """Reject overlapping CONFIRMED appointments for the patient or doctor."""
    candidate = slot_window(candidate_slot)
    conn = get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        sql = ("SELECT appointment_id, patient_id, doctor_id, slot_id "
               "FROM appointments "
               "WHERE status='CONFIRMED' AND (patient_id=%s OR doctor_id=%s)")
        params = [patient_id, doctor_id]
        if exclude_appointment_id is not None:
            sql += " AND appointment_id <> %s"
            params.append(exclude_appointment_id)
        sql += " ORDER BY appointment_id"
        cur.execute(sql, tuple(params))
        rows = cur.fetchall()
        cur.close()
    finally:
        conn.close()

    slot_cache = {}
    doctor_conflict = None
    for row in rows:
        slot_id = row["slot_id"]
        slot = slot_cache.get(slot_id)
        if slot is None:
            slot = fetch_json("Doctor",
                              f"{config.DOCTOR_URL}/api/slots/{slot_id}",
                              f"Slot {slot_id}")
            slot_cache[slot_id] = slot
        other = slot_window(slot)
        if not windows_overlap(candidate, other):
            continue
        date_text, start, _ = other
        time_text = f"{start // 60:02d}:{start % 60:02d}"
        if row["patient_id"] == patient_id:
            raise ApiError(
                "RESERVATION_CONFLICT",
                f"Patient {patient_id} already has a confirmed appointment on "
                f"{date_text} at {time_text}",
                409,
            )
        if row["doctor_id"] == doctor_id and doctor_conflict is None:
            doctor_conflict = (date_text, time_text)
    if doctor_conflict is not None:
        raise ApiError(
            "RESERVATION_CONFLICT",
            f"Doctor {doctor_id} already has a confirmed appointment on "
            f"{doctor_conflict[0]} at {doctor_conflict[1]}",
            409,
        )


# --- endpoints -------------------------------------------------------------

@app.post("/api/appointments/book")
def book_appointment():
    """Book an available slot, create the appointment and invoice, and notify the patient."""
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
    candidate_date = slot_window(slot)[0]

    # Steps 4-6 run under patient + doctor/date locks so concurrent requests
    # cannot bypass the overlap check or double-book a slot.
    with reservation_locks(patient_id, doctor_id, candidate_date):
        # Re-read the slot under the lock; a concurrent booking may have taken it.
        slot = fetch_json("Doctor", f"{config.DOCTOR_URL}/api/slots/{slot_id}",
                          f"Slot {slot_id}")
        if slot.get("doctor_id") != doctor_id:
            raise ApiError("VALIDATION_ERROR",
                           f"Slot {slot_id} does not belong to doctor {doctor_id}", 400)
        if slot.get("status") != "AVAILABLE":
            raise ApiError("SLOT_NOT_AVAILABLE",
                           f"Slot {slot_id} is already booked", 409)

        # Reject overlapping reservations for this patient (any doctor) or this
        # doctor (any patient) before touching the slot.
        check_reservation_conflicts(patient_id, doctor_id, slot)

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
    """Return one appointment by id."""
    appointment_id = path_id(appointment_id, "appointment_id")
    row = find_appointment(appointment_id)
    if row is None:
        return error("NOT_FOUND", f"Appointment {appointment_id} not found", 404)
    return jsonify(appointment_json(row))


@app.put("/api/appointments/<appointment_id>/cancel")
def cancel_appointment(appointment_id):
    """Cancel a confirmed appointment, release its slot, cancel its invoice, and notify the patient."""
    appointment_id = path_id(appointment_id, "appointment_id")
    row = find_appointment(appointment_id)
    if row is None:
        raise ApiError("NOT_FOUND", f"Appointment {appointment_id} not found", 404)
    if row["status"] != "CONFIRMED":
        raise ApiError("INVALID_STATUS",
                       f"Appointment {appointment_id} is not CONFIRMED", 409)

    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "UPDATE appointments SET status='CANCELLED' "
            "WHERE appointment_id=%s AND status='CONFIRMED'",
            (appointment_id,),
        )
        if cur.rowcount == 0:
            conn.rollback()
            raise ApiError("INVALID_STATUS",
                           f"Appointment {appointment_id} is not CONFIRMED", 409)
        conn.commit()
        cur.close()
    finally:
        conn.close()

    # Steps 3-5 of PRD 16.2 are best effort; the status change above is final.
    release_slot(row["slot_id"])
    cancel_invoice(appointment_id)
    notify(appointment_id, "CANCELLED")

    updated = find_appointment(appointment_id)
    return jsonify(appointment_json(updated))


@app.put("/api/appointments/<appointment_id>/complete")
def complete_appointment(appointment_id):
    """Complete a confirmed appointment and add one completed visit to the patient."""
    appointment_id = path_id(appointment_id, "appointment_id")
    row = find_appointment(appointment_id)
    if row is None:
        raise ApiError("NOT_FOUND", f"Appointment {appointment_id} not found", 404)
    if row["status"] != "CONFIRMED":
        raise ApiError("INVALID_STATUS",
                       f"Appointment {appointment_id} is not CONFIRMED", 409)

    # D2: earn the visit before committing COMPLETED, so a Patient outage
    # leaves the appointment CONFIRMED instead of silently losing a visit.
    status_code, _ = request_json(
        "Patient", "PUT",
        f"{config.PATIENT_URL}/api/patients/{row['patient_id']}/visits",
    )
    if status_code != 200:
        raise ApiError("SERVICE_UNAVAILABLE", "Patient Service is unavailable", 503)

    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "UPDATE appointments SET status='COMPLETED' "
            "WHERE appointment_id=%s AND status='CONFIRMED'",
            (appointment_id,),
        )
        if cur.rowcount == 0:
            conn.rollback()
            app.logger.error(
                "appointment %s: visit added but status changed concurrently",
                appointment_id,
            )
            raise ApiError("INVALID_STATUS",
                           f"Appointment {appointment_id} is not CONFIRMED", 409)
        conn.commit()
        cur.close()
    except ApiError:
        raise
    except Exception:
        app.logger.exception(
            "appointment %s: visit added but completion was not saved", appointment_id
        )
        raise
    finally:
        conn.close()

    notify(appointment_id, "COMPLETED")
    updated = find_appointment(appointment_id)
    return jsonify(appointment_json(updated))


@app.put("/api/appointments/<appointment_id>/reschedule")
def reschedule_appointment(appointment_id):
    """Move a confirmed appointment to another available slot for the same doctor."""
    appointment_id = path_id(appointment_id, "appointment_id")
    data = read_json_body()
    new_slot_id = positive_id(data, "new_slot_id")

    row = find_appointment(appointment_id)
    if row is None:
        raise ApiError("NOT_FOUND", f"Appointment {appointment_id} not found", 404)
    if row["status"] != "CONFIRMED":
        raise ApiError("INVALID_STATUS",
                       f"Appointment {appointment_id} is not CONFIRMED", 409)

    old_slot_id = row["slot_id"]
    if new_slot_id == old_slot_id:
        raise ApiError("VALIDATION_ERROR",
                       "new_slot_id must differ from the current slot", 400)

    # Step 2: validate the new slot before anything changes (PRD 15.2)
    slot = fetch_json("Doctor", f"{config.DOCTOR_URL}/api/slots/{new_slot_id}",
                      f"Slot {new_slot_id}")
    if slot.get("doctor_id") != row["doctor_id"]:
        raise ApiError(
            "VALIDATION_ERROR",
            f"Slot {new_slot_id} does not belong to doctor {row['doctor_id']}",
            400,
        )
    candidate_date = slot_window(slot)[0]
    if slot.get("status") != "AVAILABLE":
        raise ApiError("SLOT_NOT_AVAILABLE",
                       f"Slot {new_slot_id} is already booked", 409)

    with reservation_locks(row["patient_id"], row["doctor_id"], candidate_date):
        # Re-read under the lock: a concurrent cancel or reschedule may have
        # changed the appointment after the initial validation above.
        current = find_appointment(appointment_id)
        if current is None:
            raise ApiError("NOT_FOUND", f"Appointment {appointment_id} not found", 404)
        if current["status"] != "CONFIRMED":
            raise ApiError("INVALID_STATUS",
                           f"Appointment {appointment_id} is not CONFIRMED", 409)
        old_slot_id = current["slot_id"]
        if new_slot_id == old_slot_id:
            raise ApiError("VALIDATION_ERROR",
                           "new_slot_id must differ from the current slot", 400)

        # Re-read the new slot under the lock; a concurrent booking may have
        # taken it, and this keeps SLOT_NOT_AVAILABLE ahead of overlap errors.
        slot = fetch_json("Doctor",
                          f"{config.DOCTOR_URL}/api/slots/{new_slot_id}",
                          f"Slot {new_slot_id}")
        if slot.get("doctor_id") != current["doctor_id"]:
            raise ApiError(
                "VALIDATION_ERROR",
                f"Slot {new_slot_id} does not belong to doctor {current['doctor_id']}",
                400,
            )
        if slot.get("status") != "AVAILABLE":
            raise ApiError("SLOT_NOT_AVAILABLE",
                           f"Slot {new_slot_id} is already booked", 409)

        # Reject overlaps before touching the new slot. The appointment being
        # moved is excluded from the check.
        check_reservation_conflicts(
            current["patient_id"], current["doctor_id"], slot,
            exclude_appointment_id=appointment_id,
        )

        # Step 3: reserve the new slot (atomic in the Doctor service)
        status_code, _ = request_json(
            "Doctor", "PUT", f"{config.DOCTOR_URL}/api/slots/{new_slot_id}/reserve"
        )
        if status_code == 404:
            raise ApiError("NOT_FOUND", f"Slot {new_slot_id} not found", 404)
        if status_code == 409:
            raise ApiError("SLOT_NOT_AVAILABLE",
                           f"Slot {new_slot_id} is already booked", 409)
        if status_code != 200:
            raise ApiError("SERVICE_UNAVAILABLE", "Doctor Service is unavailable", 503)

        # Steps 4-5: release the old slot, then move the appointment. Any
        # failure after the reserve gives the new slot back (PRD 16.5).
        old_released = False
        conn = None
        try:
            if not release_slot_checked(old_slot_id):
                raise ApiError("SERVICE_UNAVAILABLE", "Doctor Service is unavailable", 503)
            old_released = True

            try:
                conn = get_conn()
                cur = conn.cursor()
                cur.execute(
                    "UPDATE appointments SET slot_id=%s "
                    "WHERE appointment_id=%s AND status='CONFIRMED'",
                    (new_slot_id, appointment_id),
                )
                if cur.rowcount == 0:
                    conn.rollback()
                    raise ApiError("INVALID_STATUS",
                                   f"Appointment {appointment_id} is not CONFIRMED", 409)
                conn.commit()
                cur.close()
            except ApiError:
                raise
            except Exception:
                if conn is not None:
                    conn.rollback()
                app.logger.exception("appointment %s: could not save the new slot",
                                     appointment_id)
                raise ApiError("INTERNAL_ERROR", "Could not save the reschedule", 500)
        except ApiError:
            release_slot_checked(new_slot_id)
            if old_released:
                reserve_slot_checked(old_slot_id)
            raise
        except Exception:
            app.logger.exception("appointment %s: could not check or save reschedule",
                                 appointment_id)
            release_slot_checked(new_slot_id)
            if old_released:
                reserve_slot_checked(old_slot_id)
            raise ApiError("INTERNAL_ERROR", "Could not save the reschedule", 500)
        finally:
            if conn is not None:
                conn.close()

    # Step 6: notification is best effort; the reschedule already stands.
    notification = notify(appointment_id, "RESCHEDULED")

    updated = find_appointment(appointment_id)
    result = appointment_json(updated)
    result["notification"] = notification
    return jsonify(result)


@app.get("/api/appointments")
def list_appointments():
    """List appointments by patient, or by doctor and date."""
    patient_raw = request.args.get("patient_id")
    if patient_raw is not None:
        patient_id = path_id(patient_raw, "patient_id")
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

    doctor_raw = request.args.get("doctor_id")
    date_raw = request.args.get("date")
    if doctor_raw is None or date_raw is None:
        raise ApiError("VALIDATION_ERROR",
                       "patient_id or both doctor_id and date are required", 400)
    doctor_id = path_id(doctor_raw, "doctor_id")
    slot_date = parse_slot_date(date_raw)

    conn = get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(f"SELECT {APPOINTMENT_COLUMNS} FROM appointments "
                    "WHERE doctor_id=%s ORDER BY appointment_id",
                    (doctor_id,))
        rows = cur.fetchall()
        cur.close()
    finally:
        conn.close()

    result = []
    for row in rows:
        status_code, slot = request_json(
            "Doctor", "GET", f"{config.DOCTOR_URL}/api/slots/{row['slot_id']}"
        )
        if status_code != 200 or not isinstance(slot, dict):
            raise ApiError("SERVICE_UNAVAILABLE", "Doctor Service is unavailable", 503)
        if slot.get("slot_date") != slot_date:
            continue
        item = appointment_json(row)
        item["slot"] = {
            "slot_id": slot.get("slot_id"),
            "slot_date": slot.get("slot_date"),
            "start_time": slot.get("start_time"),
        }
        result.append(item)

    result.sort(key=lambda item: item["slot"]["start_time"] or "")
    return jsonify(result)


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
