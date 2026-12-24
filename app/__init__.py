import json
import logging
import os
import time
import uuid
from datetime import datetime, timezone

from flask import Flask, g, jsonify, render_template, request
from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram, generate_latest
from prometheus_client import CONTENT_TYPE_LATEST
from werkzeug.exceptions import HTTPException


APP_VERSION = "v1.0.0"
FACILITIES = [
    {
        "id": "coimbatore",
        "name": "Coimbatore Solar Park",
        "generation_kw": 480,
        "target_kw": 500,
        "status": "Operational",
    },
    {
        "id": "madurai",
        "name": "Madurai Solar Park",
        "generation_kw": 210,
        "target_kw": 350,
        "status": "Warning",
    },
    {
        "id": "tirunelveli",
        "name": "Tirunelveli Solar Park",
        "generation_kw": 0,
        "target_kw": 400,
        "status": "Offline",
    },
]


class JsonFormatter(logging.Formatter):
    def format(self, record):
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for field in ("request_id", "method", "path", "status_code", "duration_ms", "error_type"):
            value = getattr(record, field, None)
            if value is not None:
                entry[field] = value
        return json.dumps(entry, separators=(",", ":"))


def _configure_logging(app):
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    app.logger.handlers.clear()
    app.logger.addHandler(handler)
    app.logger.setLevel(logging.INFO)
    app.logger.propagate = False


def _summary():
    return {
        "total_facilities": len(FACILITIES),
        "total_generation_kw": sum(facility["generation_kw"] for facility in FACILITIES),
        "offline_facilities": sum(facility["status"] == "Offline" for facility in FACILITIES),
    }


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        VERSION=APP_VERSION,
        SIMULATE_FAILURE=os.getenv("SIMULATE_FAILURE", "false").strip().lower() == "true",
    )
    if test_config:
        app.config.update(test_config)
    _configure_logging(app)

    registry = CollectorRegistry()
    request_count = Counter(
        "greengrid_http_requests_total",
        "HTTP requests served by the GreenGrid application",
        ("method", "status"),
        registry=registry,
    )
    request_duration = Histogram(
        "greengrid_http_request_duration_seconds",
        "HTTP request duration in seconds",
        ("method",),
        registry=registry,
    )
    summary_gauge = Gauge(
        "greengrid_facilities",
        "Solar facility totals",
        ("type",),
        registry=registry,
    )
    summary_gauge.labels("total").set(len(FACILITIES))
    summary_gauge.labels("offline").set(_summary()["offline_facilities"])
    Gauge(
        "greengrid_generation_kw",
        "Current total solar generation in kilowatts",
        registry=registry,
    ).set(_summary()["total_generation_kw"])

    @app.before_request
    def log_request_start():
        g.request_id = str(uuid.uuid4())
        g.request_started_at = time.perf_counter()
        app.logger.info(
            "request_started",
            extra={"request_id": g.request_id, "method": request.method, "path": request.path},
        )

    @app.after_request
    def log_request_end(response):
        duration = time.perf_counter() - g.request_started_at
        duration_ms = round(duration * 1000, 3)
        response.headers["X-Request-ID"] = g.request_id
        request_count.labels(request.method, str(response.status_code)).inc()
        request_duration.labels(request.method).observe(duration)
        app.logger.info(
            "request_completed",
            extra={
                "request_id": g.request_id,
                "method": request.method,
                "path": request.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            },
        )
        return response

    @app.errorhandler(Exception)
    def handle_application_error(error):
        if isinstance(error, HTTPException):
            return error
        app.logger.error(
            "application_error",
            extra={"request_id": getattr(g, "request_id", None), "error_type": type(error).__name__},
        )
        return jsonify({"error": "Internal server error"}), 500

    @app.get("/")
    def dashboard():
        return render_template("index.html", version=app.config["VERSION"])

    @app.get("/health")
    def health():
        healthy = not app.config["SIMULATE_FAILURE"]
        return jsonify({
            "application": "GreenGrid Energy",
            "status": "healthy" if healthy else "unhealthy",
            "healthy": healthy,
            "version": app.config["VERSION"],
        }), 200 if healthy else 503

    @app.get("/api/facilities")
    def facilities():
        return jsonify(FACILITIES)

    @app.get("/api/summary")
    def summary():
        return jsonify(_summary())

    @app.get("/metrics")
    def metrics():
        return app.response_class(generate_latest(registry), mimetype=CONTENT_TYPE_LATEST)

    return app