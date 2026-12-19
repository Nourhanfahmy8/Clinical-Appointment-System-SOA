import logging
from datetime import date, datetime
from decimal import Decimal
import mysql.connector
import requests
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException
import config
app = Flask(__name__)
app.json.sort_keys = False
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

HTTP_ERROR_CODES = {
    400: "VALIDATION_ERROR",
    401: "INVALID_CREDENTIALS",
    404: "NOT_FOUND",
    405: "VALIDATION_ERROR",
    409: "INVALID_STATUS",
}

INVOICE_COLUMNS = (
    "invoice_id, appointment_id, patient_id, consultation_fee, loyalty_discount, "
    "insurance_covered, booking_fee, total, status, created_at"
)


def error(code, message, status):
    """The project's single error shape."""
    return jsonify({"error": {"code": code, "message": message}}), status


class ApiError(Exception):

    def __init__(self, code, message, status):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


@app.errorhandler(ApiError)
def handle_api_error(exc):
    return error(exc.code, exc.message, exc.status)


def get_conn():
    return mysql.connector.connect(**config.DB)




def money(value):

    return round(Decimal(str(value)), 2)#Decimal rounded to 2 places


def plain(value):

    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return value


def read_json_body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError("VALIDATION_ERROR", "Request body must be JSON", 400)
    return data


def positive_id(data, key): #IDs should be positive alse return Error 400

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


def fetch_json(service, url, what):

    try:
        response = requests.get(url, timeout=config.HTTP_TIMEOUT)
    except requests.exceptions.RequestException:
        raise ApiError("SERVICE_UNAVAILABLE", f"{service} Service is unavailable", 503)

    if response.status_code == 404:
        raise ApiError("NOT_FOUND", f"{what} not found", 404)
    if response.status_code != 200:
        raise ApiError("SERVICE_UNAVAILABLE", f"{service} Service is unavailable", 503)

    try:
        body = response.json()
    except ValueError:
        body = None
    if not isinstance(body, dict):
        raise ApiError("SERVICE_UNAVAILABLE",
                       f"{service} Service returned an invalid response", 503)
    return body


def load_plan(plan_code):

    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT plan_code, coverage_percent, max_coverage "
            "FROM insurance_plans WHERE plan_code=%s",
            (plan_code,),
        )
        row = cur.fetchone()
        cur.close()
    finally:
        conn.close()
    if row is None:
        return None
    return {"plan_code": row[0],
            "coverage_percent": Decimal(str(row[1])),
            "max_coverage": Decimal(str(row[2]))}


def calculate(patient_id, doctor_id):

    doctor = fetch_json("Doctor", f"{config.DOCTOR_URL}/api/doctors/{doctor_id}",
                        f"Doctor {doctor_id}")
    patient = fetch_json("Patient", f"{config.PATIENT_URL}/api/patients/{patient_id}",
                         f"Patient {patient_id}")

    try:
        fee = money(doctor["consultation_fee"])
        visits = int(patient["completed_visits"])
    except (KeyError, TypeError, ValueError, ArithmeticError):
        raise ApiError("SERVICE_UNAVAILABLE",
                       "Doctor or Patient Service returned an invalid response", 503)
    plan_code = patient.get("insurance_plan_code")

    # 1-2: fee and loyalty discount (>= threshold, not >)
    if visits >= config.LOYALTY_THRESHOLD:
        loyalty_discount = money(fee * Decimal(str(config.LOYALTY_DISCOUNT)))
    else:
        loyalty_discount = money(0)

    # 3
    after_discount = money(fee - loyalty_discount)

    # 4: percentage first, then the cap
    insurance_covered = money(0)
    if plan_code:
        plan = load_plan(plan_code)
        if plan is None:
            raise ApiError("NOT_FOUND", f"Insurance plan {plan_code} not found", 404)
        percentage = money(after_discount * plan["coverage_percent"] / Decimal(100))
        insurance_covered = min(percentage, money(plan["max_coverage"]))

    # 5-6
    booking_fee = money(config.BOOKING_FEE)
    total = money(after_discount - insurance_covered + booking_fee)

    return {
        "patient_id": patient_id,
        "doctor_id": doctor_id,
        "consultation_fee": fee,
        "loyalty_discount": loyalty_discount,
        "insurance_plan": plan_code if plan_code else None,
        "insurance_covered": insurance_covered,
        "booking_fee": booking_fee,
        "total": total,
    }


def find_invoice(appointment_id):

    conn = get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(
            f"SELECT {INVOICE_COLUMNS} FROM invoices WHERE appointment_id=%s",
            (appointment_id,),
        )
        row = cur.fetchone()
        cur.close()
        return row
    finally:
        conn.close()


def invoice_json(row):
    return {key: plain(value) for key, value in row.items()}


# ------ endpoints------

@app.get("/health")
def health():
    """Report service liveness."""
    return jsonify({"service": config.SERVICE_NAME, "status": "UP"})


@app.get("/api/billing/plans/<plan_code>")
def get_plan(plan_code):
    """Return one insurance plan by code."""
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT plan_code, plan_name, coverage_percent, max_coverage "
            "FROM insurance_plans WHERE plan_code=%s",
            (plan_code,),
        )
        row = cur.fetchone()
        cur.close()
        if row is None:
            return error("NOT_FOUND", f"Plan {plan_code} not found", 404)
        return jsonify({
            "plan_code": row[0],
            "plan_name": row[1],
            "coverage_percent": float(row[2]),
            "max_coverage": float(row[3]),
        })
    finally:
        conn.close()


@app.post("/api/billing/quote")
def quote():
    """Calculate the price breakdown for a patient and doctor."""
    data = read_json_body()
    patient_id = positive_id(data, "patient_id")
    doctor_id = positive_id(data, "doctor_id")

    result = calculate(patient_id, doctor_id)
    return jsonify({key: plain(value) for key, value in result.items()})


@app.post("/api/billing/invoices")
def create_invoice():
    """Create the invoice for a booked appointment."""

    data = read_json_body()
    appointment_id = positive_id(data, "appointment_id")
    patient_id = positive_id(data, "patient_id")
    doctor_id = positive_id(data, "doctor_id")

    duplicate = ApiError("INVALID_STATUS",
                         f"Appointment {appointment_id} already has an invoice", 409)

    # cheap check first; the UNIQUE key below still guards the race between two requests
    if find_invoice(appointment_id) is not None:
        raise duplicate

    result = calculate(patient_id, doctor_id)

    conn = get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        try:
            cur.execute(
                "INSERT INTO invoices (appointment_id, patient_id, consultation_fee, "
                "loyalty_discount, insurance_covered, booking_fee, total, status) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, 'ISSUED')",
                (appointment_id, patient_id, result["consultation_fee"],
                 result["loyalty_discount"], result["insurance_covered"],
                 result["booking_fee"], result["total"]),
            )
            conn.commit()
        except mysql.connector.IntegrityError:
            raise duplicate
        invoice_id = cur.lastrowid
        cur.execute("SELECT created_at FROM invoices WHERE invoice_id=%s", (invoice_id,))
        created_at = cur.fetchone()["created_at"]
        cur.close()
    finally:
        conn.close()

    return jsonify({
        "invoice_id": invoice_id,
        "appointment_id": appointment_id,
        "patient_id": patient_id,
        "doctor_id": doctor_id,
        "consultation_fee": plain(result["consultation_fee"]),
        "loyalty_discount": plain(result["loyalty_discount"]),
        "insurance_plan": result["insurance_plan"],
        "insurance_covered": plain(result["insurance_covered"]),
        "booking_fee": plain(result["booking_fee"]),
        "total": plain(result["total"]),
        "status": "ISSUED",
        "created_at": plain(created_at),
    }), 201


@app.get("/api/billing/invoices/<appointment_id>")
def get_invoice(appointment_id):
    """Return the invoice for an appointment."""
    appointment_id = path_id(appointment_id, "appointment_id")
    row = find_invoice(appointment_id)
    if row is None:
        return error("NOT_FOUND", f"No invoice for appointment {appointment_id}", 404)
    return jsonify(invoice_json(row))


@app.put("/api/billing/invoices/<appointment_id>/cancel")
def cancel_invoice(appointment_id):
    """Cancel an issued invoice."""
    appointment_id = path_id(appointment_id, "appointment_id")

    conn = get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        # one statement: only an ISSUED invoice can be cancelled
        cur.execute(
            "UPDATE invoices SET status='CANCELLED' "
            "WHERE appointment_id=%s AND status='ISSUED'",
            (appointment_id,),
        )
        changed = cur.rowcount
        conn.commit()

        if changed == 0:
            cur.execute("SELECT status FROM invoices WHERE appointment_id=%s",
                        (appointment_id,))
            if cur.fetchone() is None:
                raise ApiError("NOT_FOUND",
                               f"No invoice for appointment {appointment_id}", 404)
            raise ApiError("INVALID_STATUS",
                           f"Invoice for appointment {appointment_id} is already cancelled", 409)

        cur.execute(f"SELECT {INVOICE_COLUMNS} FROM invoices WHERE appointment_id=%s",
                    (appointment_id,))
        row = cur.fetchone()
        cur.close()
    finally:
        conn.close()

    return jsonify(invoice_json(row))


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