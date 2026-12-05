"""Class-based HTTP controller for appointment booking, tracking, and cancellation."""

from __future__ import annotations

from flask import Response

from app.controllers.base_controller import BaseController
from app.services.appointment_service import AppointmentService


class AppointmentController(BaseController):
    """Handles HTTP requests for `/api/appointments` and dashboard summary endpoints."""

    def __init__(self, appointment_service: AppointmentService) -> None:
        super().__init__()
        self._appointment_service = appointment_service

    def book_appointment(self) -> tuple[Response, int]:
        """Handle `POST /api/appointments`."""

        def action() -> tuple[Response, int]:
            payload = self.get_json_body(required=True)
            self.require_fields(
                payload,
                ["patient_id", "doctor_id", "appointment_date", "time_slot", "reason"],
            )
            appointment = self._appointment_service.book_appointment(payload)
            return self.created(
                data=appointment.to_dict(),
                message="Appointment booked successfully.",
            )

        return self.handle_action(action)

    def list_appointments(self) -> tuple[Response, int]:
        """Handle `GET /api/appointments`."""

        def action() -> tuple[Response, int]:
            patient_id = self.get_query_param("patient_id")
            doctor_id = self.get_query_param("doctor_id")
            status = self.get_query_param("status")
            appointment_date = self.get_query_param("date")

            appointments = self._appointment_service.list_appointments(
                patient_id=patient_id,
                doctor_id=doctor_id,
                status=status,
                appointment_date=appointment_date,
            )
            return self.ok(
                data=[appt.to_dict() for appt in appointments],
                message="Appointments retrieved successfully.",
            )

        return self.handle_action(action)

    def get_appointment(self, appointment_id: str) -> tuple[Response, int]:
        """Handle `GET /api/appointments/<appointment_id>`."""

        def action() -> tuple[Response, int]:
            appointment = self._appointment_service.get_appointment(appointment_id)
            return self.ok(
                data=appointment.to_dict(),
                message="Appointment retrieved successfully.",
            )

        return self.handle_action(action)

    def update_appointment_status(self, appointment_id: str) -> tuple[Response, int]:
        """Handle `PATCH /api/appointments/<appointment_id>/status`."""

        def action() -> tuple[Response, int]:
            payload = self.get_json_body(required=True)
            self.require_fields(payload, ["status"])
            appointment = self._appointment_service.update_appointment_status(
                appointment_id=appointment_id,
                status_value=payload["status"],
                cancellation_reason=payload.get("cancellation_reason"),
            )
            return self.ok(
                data=appointment.to_dict(),
                message="Appointment status updated successfully.",
            )

        return self.handle_action(action)

    def cancel_appointment(self, appointment_id: str) -> tuple[Response, int]:
        """Handle `DELETE /api/appointments/<appointment_id>`."""

        def action() -> tuple[Response, int]:
            payload = self.get_json_body(required=False)
            appointment = self._appointment_service.cancel_appointment(
                appointment_id=appointment_id,
                cancellation_reason=payload.get("cancellation_reason"),
            )
            return self.ok(
                data=appointment.to_dict(),
                message="Appointment cancelled successfully.",
            )

        return self.handle_action(action)

    def get_dashboard_summary(self) -> tuple[Response, int]:
        """Handle `GET /api/dashboard/summary`."""

        def action() -> tuple[Response, int]:
            summary = self._appointment_service.get_dashboard_summary()
            return self.ok(
                data=summary,
                message="Dashboard summary retrieved successfully.",
            )

        return self.handle_action(action)
