"""Class-based HTTP controller for doctor directory and availability endpoints."""

from __future__ import annotations

from datetime import date

from flask import Response

from app.controllers.base_controller import BaseController
from app.services.appointment_service import AppointmentService
from app.services.doctor_service import DoctorService


class DoctorController(BaseController):
    """Handles HTTP requests for `/api/doctors` resources."""

    def __init__(
        self,
        doctor_service: DoctorService,
        appointment_service: AppointmentService,
    ) -> None:
        super().__init__()
        self._doctor_service = doctor_service
        self._appointment_service = appointment_service

    def register_doctor(self) -> tuple[Response, int]:
        """Handle `POST /api/doctors`."""

        def action() -> tuple[Response, int]:
            payload = self.get_json_body(required=True)
            self.require_fields(payload, ["name", "email", "phone", "specialization"])
            doctor = self._doctor_service.register_doctor(payload)
            return self.created(
                data=doctor.to_dict(),
                message="Doctor registered successfully.",
            )

        return self.handle_action(action)

    def list_doctors(self) -> tuple[Response, int]:
        """Handle `GET /api/doctors`."""

        def action() -> tuple[Response, int]:
            specialization = self.get_query_param("specialization")
            available = self.get_query_param("available")
            search = self.get_query_param("search")
            doctors = self._doctor_service.list_doctors(
                specialization=specialization,
                available=available,
                search=search,
            )
            return self.ok(
                data=[doctor.to_dict() for doctor in doctors],
                message="Doctors retrieved successfully.",
            )

        return self.handle_action(action)

    def list_specializations(self) -> tuple[Response, int]:
        """Handle `GET /api/doctors/specializations`."""

        def action() -> tuple[Response, int]:
            specializations = self._doctor_service.list_specializations()
            return self.ok(
                data=specializations,
                message="Specializations retrieved successfully.",
            )

        return self.handle_action(action)

    def get_doctor(self, doctor_id: str) -> tuple[Response, int]:
        """Handle `GET /api/doctors/<doctor_id>`."""

        def action() -> tuple[Response, int]:
            doctor = self._doctor_service.get_doctor(doctor_id)
            return self.ok(
                data=doctor.to_dict(),
                message="Doctor retrieved successfully.",
            )

        return self.handle_action(action)

    def update_doctor(self, doctor_id: str) -> tuple[Response, int]:
        """Handle `PUT /api/doctors/<doctor_id>`."""

        def action() -> tuple[Response, int]:
            payload = self.get_json_body(required=True)
            doctor = self._doctor_service.update_doctor(doctor_id, payload)
            return self.ok(
                data=doctor.to_dict(),
                message="Doctor updated successfully.",
            )

        return self.handle_action(action)

    def update_availability(self, doctor_id: str) -> tuple[Response, int]:
        """Handle `PATCH /api/doctors/<doctor_id>/availability`."""

        def action() -> tuple[Response, int]:
            payload = self.get_json_body(required=True)
            doctor = self._doctor_service.update_availability(doctor_id, payload)
            return self.ok(
                data=doctor.to_dict(),
                message="Doctor availability updated successfully.",
            )

        return self.handle_action(action)

    def get_doctor_slots(self, doctor_id: str) -> tuple[Response, int]:
        """Handle `GET /api/doctors/<doctor_id>/slots?date=YYYY-MM-DD`."""

        def action() -> tuple[Response, int]:
            target_date = self.get_query_param("date") or date.today().isoformat()
            slot_summary = self._appointment_service.get_doctor_slots_for_date(
                doctor_id=doctor_id,
                appointment_date=target_date,
            )
            return self.ok(
                data=slot_summary,
                message="Doctor slots retrieved successfully.",
            )

        return self.handle_action(action)
