
"""MediBook service skeleton — see config.py for name, port and settings."""

import logging
import re
import requests
import mysql.connector

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException
from werkzeug.security import generate_password_hash, check_password_hash

import config

app = Flask(__name__)
# prevent Flask from sorting the keys in the JSON response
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


def error(code, message, status):
    """The project's single error shape."""
    return jsonify({"error": {"code": code, "message": message}}), status


def get_conn():
    """Open a connection to the service's own database (config.py holds the settings)."""
    return mysql.connector.connect(**config.DB)


@app.post("/api/patients/register")
def register_patient():
    """Register a patient and optionally validate the insurance plan with Billing."""

    # receive the patients information from the request body
    data = request.get_json(silent=True)

    # check that the request body is a JSON object
    if not isinstance(data, dict):
        return error("VALIDATION_ERROR", "Request body must be JSON", 400)

    # get the patient information from the request body
    name = data.get("name")
    email = data.get("email")
    phone = data.get("phone")
    password = data.get("password")
    plan_code = data.get("insurance_plan_code")

    # validate name
    if not isinstance(name, str) or not name.strip():
        return error("VALIDATION_ERROR", "Name is required", 400)

    # validate email
    if not isinstance(email, str) or "@" not in email:
        return error("VALIDATION_ERROR", "Invalid email", 400)

    email = email.strip().lower()

    # validate phone: 11 digits starting with 01
    if not isinstance(phone, str) or not re.fullmatch(r"01\d{9}", phone):
        return error("VALIDATION_ERROR", "Phone must contain 11 digits and start with 01", 400)

    # validate password
    if not isinstance(password, str) or len(password) < 6:
        return error("VALIDATION_ERROR", "Password must be at least 6 characters", 400)

    # validate optional insurance plan code
    if plan_code is not None:
        if not isinstance(plan_code, str) or not plan_code.strip():
            return error("VALIDATION_ERROR", "Invalid insurance plan code", 400)

        plan_code = plan_code.strip().upper()

    conn = None
    cursor = None

    try:
        conn = get_conn()
        cursor = conn.cursor(dictionary=True)

        # check whether the email already exists
        cursor.execute(
            "SELECT patient_id FROM patients WHERE email = %s",
            (email,)
        )

        # fetch the matching patient if one exists
        existing_patient = cursor.fetchone()

        # if the email already exists, return a 409 conflict error
        if existing_patient:
            return error("EMAIL_EXISTS", "Email is already registered", 409)

        # if an insurance plan was provided, ask Billing if the plan exists
        if plan_code is not None:

            try:
                # call the billing service to check if the insurance plan exists
                response = requests.get(
                    f"{config.BILLING_URL}/api/billing/plans/{plan_code}",
                    timeout=config.HTTP_TIMEOUT
                )

            # return a 503 error if the billing service is unavailable
            except requests.exceptions.RequestException:
                return error(
                    "SERVICE_UNAVAILABLE",
                    "Billing Service is unavailable",
                    503
                )

            # if the insurance plan doesn't exist in the billing service it returns 404
            # then the patient service returns 400 because the information sent to register by the patient is invalid
            if response.status_code == 404:
                return error(
                    "VALIDATION_ERROR",
                    "Insurance plan does not exist",
                    400
                )

            # return 503 if Billing returns an unexpected response
            if response.status_code != 200:
                return error(
                    "SERVICE_UNAVAILABLE",
                    "Could not verify insurance plan",
                    503
                )

        # hash the password before saving it
        password_hash = generate_password_hash(password)

        # insert the patient into the patients table
        cursor.execute(
            """
            INSERT INTO patients
                (name, email, phone, password_hash, insurance_plan_code)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (name.strip(), email, phone, password_hash, plan_code)
        )

        conn.commit()

        # get the new patient_id of the inserted patient
        new_patient_id = cursor.lastrowid

        # return the new patient information in the response without the password
        return jsonify({
            "patient_id": new_patient_id,
            "name": name.strip(),
            "email": email,
            "phone": phone,
            "insurance_plan_code": plan_code,
            "completed_visits": 0
        }), 201

    except mysql.connector.IntegrityError:
        # if the email already exists, return a 409 conflict error
        return error("EMAIL_EXISTS", "Email is already registered", 409)

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.post("/api/patients/login")
def login_patient():
    """Verify patient credentials and return the patient id and name."""

    # receives the patients info from the request body
    data = request.get_json(silent=True)

    # validate the request body to make sure it contains the required fields and that it is a json object
    if not isinstance(data, dict):
        return error("VALIDATION_ERROR", "Request body must be JSON", 400)

    # it checks both the email and password
    email = data.get("email")
    password = data.get("password")

    if not isinstance(email, str) or not email.strip():
        return error("VALIDATION_ERROR", "Email is required", 400)

    if not isinstance(password, str) or not password:
        return error("VALIDATION_ERROR", "Password is required", 400)

    conn = None
    cursor = None

    try:
        # connect to the database
        conn = get_conn()
        cursor = conn.cursor(dictionary=True)

        # search for a patient using their email
        cursor.execute(
            """
            SELECT patient_id, name, password_hash
            FROM patients
            WHERE email = %s
            """,
            (email.strip().lower(),)
        )

        patient = cursor.fetchone()

        # if the input for login is not correct return a 401 error
        if not patient or not check_password_hash(patient["password_hash"], password):
            return error(
                "INVALID_CREDENTIALS",
                "Email or password is incorrect",
                401
            )

        # if the email and password are correct, return the patient's ID and name
        return jsonify({
            "patient_id": patient["patient_id"],
            "name": patient["name"]
        }), 200

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.get("/api/patients/<int:patient_id>")
def get_patient(patient_id):
    """Return a patient profile without the password hash."""

    conn = None
    cursor = None

    try:
        # connect to the database
        conn = get_conn()
        cursor = conn.cursor(dictionary=True)

        # select everything except the password hash
        cursor.execute(
            """
            SELECT patient_id, patient_id AS id, name, email, phone,
                   insurance_plan_code, completed_visits
            FROM patients
            WHERE patient_id = %s
            """,
            (patient_id,)
        )

        patient = cursor.fetchone()

        # check if the patient doesn't exist
        if not patient:
            return error("NOT_FOUND", "Patient not found", 404)

        return jsonify(patient), 200

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.put("/api/patients/<int:patient_id>/visits")
def add_visit(patient_id):
    """Add one completed visit to a patient."""

    conn = None
    cursor = None

    try:
        # connect to the database
        conn = get_conn()
        cursor = conn.cursor(dictionary=True)

        # check that the patient exists
        cursor.execute(
            "SELECT patient_id FROM patients WHERE patient_id = %s",
            (patient_id,)
        )

        patient = cursor.fetchone()

        # return error if the patient doesn't exist
        if not patient:
            return error("NOT_FOUND", "Patient not found", 404)

        # increase completed_visits by one
        cursor.execute(
            """
            UPDATE patients
            SET completed_visits = completed_visits + 1
            WHERE patient_id = %s
            """,
            (patient_id,)
        )

        conn.commit()

        # get the updated number of visits
        cursor.execute(
            "SELECT completed_visits FROM patients WHERE patient_id = %s",
            (patient_id,)
        )

        result = cursor.fetchone()

        # return the updated number of visits in the response
        return jsonify({
            "patient_id": patient_id,
            "completed_visits": result["completed_visits"]
        }), 200

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()
            
      
@app.get("/api/patients/<int:patient_id>/appointments")
def get_patient_appointments(patient_id):
    """Return a patient profile together with all of their appointments."""

    conn = None
    cursor = None

    try:
        # connect to the database
        conn = get_conn()
        cursor = conn.cursor(dictionary=True)

        # look up the patient in the patient table 
        cursor.execute(
            """
            SELECT patient_id, patient_id AS id, name, email, phone,
                   insurance_plan_code, completed_visits
            FROM patients
            WHERE patient_id = %s
            """,
            (patient_id,)
        )

        patient = cursor.fetchone()

        # return 404 if the patient does not exist
        if not patient:
            return error("NOT_FOUND", "Patient not found", 404)

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

    # call the Appointment service for this patient's appointments
    try:
        # send a get request to the Appointment service with the patient_id 
        response = requests.get(
            f"{config.APPOINTMENT_URL}/api/appointments",
            params={"patient_id": patient_id},
            timeout=config.HTTP_TIMEOUT
        )
    except requests.exceptions.RequestException:
        # return a 503 error if the Appointment service is unavailable
        return error(
            "SERVICE_UNAVAILABLE",
            "Appointment Service is unavailable",
            503
        )

    # if the appointment doesnt return a 200 status code
    if response.status_code != 200:
        return error(
            "SERVICE_UNAVAILABLE",
            "Appointment Service is unavailable",
            503
        )

    # read the appointment list 
    try:
        appointments = response.json()
    # return error if the response is not a valid JSON
    except ValueError:
        return error(
            "SERVICE_UNAVAILABLE",
            "Appointment Service returned an invalid response",
            503
        )

    # check that the appointments data is a list
    if not isinstance(appointments, list):
        return error(
            "SERVICE_UNAVAILABLE",
            "Invalid appointments data from Appointment Service",
            503
        )
    
    # combine the profile information with the appointments of the patient
    return jsonify({
        "patient": patient,
        "appointments": appointments
    }), 200
    
          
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
