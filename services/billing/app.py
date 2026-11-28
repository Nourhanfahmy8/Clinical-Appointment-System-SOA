"""MediBook service skeleton — see config.py for name, port and settings."""

import logging
import mysql.connector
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

def get_conn():
    """Open a connection to the service's own database (config.py holds the settings)."""
    return mysql.connector.connect(**config.DB)

@app.get("/health")
def health():
    return jsonify({"service": config.SERVICE_NAME, "status": "UP"})


@app.get("/api/billing/plans/<plan_code>")
def get_conn():
    """Open a connection to the database (settings are in config.py)."""
    return mysql.connector.connect(**config.DB)


@app.get("/api/billing/plans/<plan_code>")
def get_plan(plan_code):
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
