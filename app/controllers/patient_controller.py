"""Class-based HTTP controller for patient registration and management endpoints."""

from __future__ import annotations

from flask import Response

from app.controllers.base_controller import BaseController
from app.services.patient_service import PatientService


class PatientController(BaseController):
    """Handles HTTP requests for `/api/patients` resources."""

    def __init__(self, patient_service: PatientService) -> None:
        super().__init__()
        self._patient_service = patient_service

    def register_patient(self) -> tuple[Response, int]:
        """Handle `POST /api/patients`."""

        def action() -> tuple[Response, int]:
            payload = self.get_json_body(required=True)
            self.require_fields(payload, ["name", "email", "phone", "age", "gender"])
            patient = self._patient_service.register_patient(payload)
            return self.created(
                data=patient.to_dict(),
                message="Patient registered successfully.",
            )

        return self.handle_action(action)

    def list_patients(self) -> tuple[Response, int]:
        """Handle `GET /api/patients`."""

        def action() -> tuple[Response, int]:
            search = self.get_query_param("search")
            active = self.get_query_param("active")
            patients = self._patient_service.list_patients(search=search, active=active)
            return self.ok(
                data=[patient.to_dict() for patient in patients],
                message="Patients retrieved successfully.",
            )

        return self.handle_action(action)

    def get_patient(self, patient_id: str) -> tuple[Response, int]:
        """Handle `GET /api/patients/<patient_id>`."""

        def action() -> tuple[Response, int]:
            patient = self._patient_service.get_patient(patient_id)
            return self.ok(
                data=patient.to_dict(),
                message="Patient retrieved successfully.",
            )

        return self.handle_action(action)

    def update_patient(self, patient_id: str) -> tuple[Response, int]:
        """Handle `PUT /api/patients/<patient_id>`."""

        def action() -> tuple[Response, int]:
            payload = self.get_json_body(required=True)
            patient = self._patient_service.update_patient(patient_id, payload)
            return self.ok(
                data=patient.to_dict(),
                message="Patient updated successfully.",
            )

        return self.handle_action(action)

    def delete_patient(self, patient_id: str) -> tuple[Response, int]:
        """Handle `DELETE /api/patients/<patient_id>`."""

        def action() -> tuple[Response, int]:
            patient = self._patient_service.delete_patient(patient_id)
            return self.ok(
                data=patient.to_dict(),
                message="Patient deleted successfully.",
            )

        return self.handle_action(action)
