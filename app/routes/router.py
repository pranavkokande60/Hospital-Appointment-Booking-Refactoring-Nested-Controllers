"""Lightweight modular Flask routing layer delegating directly to controllers."""

from __future__ import annotations

from flask import Blueprint, Response, current_app

from app.controllers.appointment_controller import AppointmentController
from app.controllers.doctor_controller import DoctorController
from app.controllers.patient_controller import PatientController
from app.utils.response import success_response


def create_api_blueprint(
    patient_controller: PatientController,
    doctor_controller: DoctorController,
    appointment_controller: AppointmentController,
) -> Blueprint:
    """Create and configure the `/api` blueprint with flat, single-purpose routes."""
    api = Blueprint("api", __name__, url_prefix="/api")

    @api.get("/health")
    def health_check() -> tuple[Response, int]:
        return success_response(
            data={
                "status": "healthy",
                "hospital_name": current_app.config.get(
                    "HOSPITAL_NAME", "CarePulse General Hospital"
                ),
                "environment": current_app.config.get("ENV", "development"),
            },
            message="Hospital Appointment Booking API is running.",
        )

    # Dashboard stats route
    api.add_url_rule(
        "/dashboard/summary",
        view_func=appointment_controller.get_dashboard_summary,
        methods=["GET"],
    )

    # Patient routes
    api.add_url_rule(
        "/patients",
        view_func=patient_controller.register_patient,
        methods=["POST"],
    )
    api.add_url_rule(
        "/patients",
        view_func=patient_controller.list_patients,
        methods=["GET"],
    )
    api.add_url_rule(
        "/patients/<string:patient_id>",
        view_func=patient_controller.get_patient,
        methods=["GET"],
    )
    api.add_url_rule(
        "/patients/<string:patient_id>",
        view_func=patient_controller.update_patient,
        methods=["PUT"],
    )
    api.add_url_rule(
        "/patients/<string:patient_id>",
        view_func=patient_controller.delete_patient,
        methods=["DELETE"],
    )

    # Doctor routes
    api.add_url_rule(
        "/doctors",
        view_func=doctor_controller.register_doctor,
        methods=["POST"],
    )
    api.add_url_rule(
        "/doctors",
        view_func=doctor_controller.list_doctors,
        methods=["GET"],
    )
    api.add_url_rule(
        "/doctors/specializations",
        view_func=doctor_controller.list_specializations,
        methods=["GET"],
    )
    api.add_url_rule(
        "/doctors/<string:doctor_id>",
        view_func=doctor_controller.get_doctor,
        methods=["GET"],
    )
    api.add_url_rule(
        "/doctors/<string:doctor_id>",
        view_func=doctor_controller.update_doctor,
        methods=["PUT"],
    )
    api.add_url_rule(
        "/doctors/<string:doctor_id>/availability",
        view_func=doctor_controller.update_availability,
        methods=["PATCH"],
    )
    api.add_url_rule(
        "/doctors/<string:doctor_id>/slots",
        view_func=doctor_controller.get_doctor_slots,
        methods=["GET"],
    )

    # Appointment routes
    api.add_url_rule(
        "/appointments",
        view_func=appointment_controller.book_appointment,
        methods=["POST"],
    )
    api.add_url_rule(
        "/appointments",
        view_func=appointment_controller.list_appointments,
        methods=["GET"],
    )
    api.add_url_rule(
        "/appointments/<string:appointment_id>",
        view_func=appointment_controller.get_appointment,
        methods=["GET"],
    )
    api.add_url_rule(
        "/appointments/<string:appointment_id>/status",
        view_func=appointment_controller.update_appointment_status,
        methods=["PATCH"],
    )
    api.add_url_rule(
        "/appointments/<string:appointment_id>",
        view_func=appointment_controller.cancel_appointment,
        methods=["DELETE"],
    )

    return api
