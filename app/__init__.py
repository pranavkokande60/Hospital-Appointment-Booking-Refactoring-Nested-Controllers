"""Application factory, dependency wiring, logging, and centralized error handling."""

from __future__ import annotations

import logging
import sqlite3
from typing import Any

from flask import Flask, Response
from werkzeug.exceptions import BadRequest, MethodNotAllowed, NotFound

from app.config import load_config
from app.controllers.appointment_controller import AppointmentController
from app.controllers.doctor_controller import DoctorController
from app.controllers.patient_controller import PatientController
from app.database.connection import DatabaseManager
from app.database.seed import seed_initial_data
from app.repositories.appointment_repository import SQLiteAppointmentRepository
from app.repositories.doctor_repository import SQLiteDoctorRepository
from app.repositories.patient_repository import SQLitePatientRepository
from app.routes.router import create_api_blueprint
from app.routes.web import create_web_blueprint
from app.services.appointment_service import AppointmentService
from app.services.doctor_service import DoctorService
from app.services.patient_service import PatientService
from app.utils.response import AppError, error_response


def _configure_logging(level_name: str = "INFO") -> None:
    """Configure application-wide structured logging."""
    level = getattr(logging, level_name.upper(), logging.INFO)
    root_logger = logging.getLogger()
    if not root_logger.handlers:
        logging.basicConfig(
            level=level,
            format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        )
    else:
        root_logger.setLevel(level)


def _register_error_handlers(app: Flask) -> None:
    """Register centralized JSON error handlers without exposing internals."""
    logger = logging.getLogger("app.error_handler")

    @app.errorhandler(AppError)
    def handle_app_error(exc: AppError) -> tuple[Response, int]:
        logger.warning("Application error [%s]: %s", exc.error_code, exc.message)
        return error_response(
            message=exc.message,
            status_code=exc.status_code,
            error_code=exc.error_code,
            details=exc.details,
        )

    @app.errorhandler(BadRequest)
    def handle_bad_request(exc: BadRequest) -> tuple[Response, int]:
        return error_response(
            message="Malformed or invalid HTTP request.",
            status_code=400,
            error_code="BAD_REQUEST",
        )

    @app.errorhandler(NotFound)
    def handle_not_found(exc: NotFound) -> tuple[Response, int]:
        return error_response(
            message="The requested endpoint was not found.",
            status_code=404,
            error_code="NOT_FOUND",
        )

    @app.errorhandler(MethodNotAllowed)
    def handle_method_not_allowed(exc: MethodNotAllowed) -> tuple[Response, int]:
        return error_response(
            message="HTTP method is not allowed for this endpoint.",
            status_code=405,
            error_code="METHOD_NOT_ALLOWED",
        )

    @app.errorhandler(sqlite3.Error)
    def handle_database_error(exc: sqlite3.Error) -> tuple[Response, int]:
        logger.exception("Database error caught by centralized error handler.")
        return error_response(
            message="A database error occurred while processing your request.",
            status_code=500,
            error_code="DATABASE_ERROR",
        )

    @app.errorhandler(Exception)
    def handle_unexpected_error(exc: Exception) -> tuple[Response, int]:
        logger.exception("Unhandled exception caught by centralized error handler.")
        return error_response(
            message="An unexpected internal server error occurred.",
            status_code=500,
            error_code="INTERNAL_SERVER_ERROR",
        )


def create_app(
    config: dict[str, Any] | None = None,
    patient_service: PatientService | None = None,
    doctor_service: DoctorService | None = None,
    appointment_service: AppointmentService | None = None,
) -> Flask:
    """Construct and configure the Flask application with injected dependencies."""
    resolved_config = load_config(overrides=config)
    _configure_logging(resolved_config.log_level)

    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )
    app.config.update(resolved_config.to_flask_mapping())

    # Database & repository layer
    db_manager = DatabaseManager(db_path=resolved_config.database_path)
    patient_repo = SQLitePatientRepository(db_manager)
    doctor_repo = SQLiteDoctorRepository(db_manager)
    appointment_repo = SQLiteAppointmentRepository(db_manager)

    if resolved_config.seed_demo_data:
        seed_initial_data(
            patient_repo=patient_repo,
            doctor_repo=doctor_repo,
            appointment_repo=appointment_repo,
        )

    # Service layer wired via dependency injection
    resolved_patient_service = patient_service or PatientService(
        repository=patient_repo,
        appointment_repository=appointment_repo,
    )
    resolved_doctor_service = doctor_service or DoctorService(repository=doctor_repo)
    resolved_appointment_service = appointment_service or AppointmentService(
        repository=appointment_repo,
        patient_service=resolved_patient_service,
        doctor_service=resolved_doctor_service,
    )

    # Class-based controller layer
    patient_controller = PatientController(patient_service=resolved_patient_service)
    doctor_controller = DoctorController(
        doctor_service=resolved_doctor_service,
        appointment_service=resolved_appointment_service,
    )
    appointment_controller = AppointmentController(
        appointment_service=resolved_appointment_service
    )

    app.extensions["database"] = db_manager
    app.extensions["repositories"] = {
        "patient_repository": patient_repo,
        "doctor_repository": doctor_repo,
        "appointment_repository": appointment_repo,
    }
    app.extensions["services"] = {
        "patient_service": resolved_patient_service,
        "doctor_service": resolved_doctor_service,
        "appointment_service": resolved_appointment_service,
    }
    app.extensions["controllers"] = {
        "patient_controller": patient_controller,
        "doctor_controller": doctor_controller,
        "appointment_controller": appointment_controller,
    }

    # Blueprints
    app.register_blueprint(create_web_blueprint())
    app.register_blueprint(
        create_api_blueprint(
            patient_controller=patient_controller,
            doctor_controller=doctor_controller,
            appointment_controller=appointment_controller,
        )
    )

    _register_error_handlers(app)

    return app
