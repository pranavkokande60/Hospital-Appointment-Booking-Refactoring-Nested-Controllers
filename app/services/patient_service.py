"""Patient business logic and validation service."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from app.models.patient import Patient
from app.repositories.base import AppointmentRepository, PatientRepository
from app.utils.response import ConflictError, InvalidOperationError, NotFoundError, ValidationError
from app.utils.validators import (
    validate_age,
    validate_blood_group,
    validate_boolean,
    validate_email,
    validate_gender,
    validate_non_empty_str,
    validate_optional_str,
    validate_phone,
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _parse_optional_bool_param(value: str | None, param_name: str) -> bool | None:
    if value is None:
        return None
    normalized = value.strip().lower()
    if normalized in {"true", "1", "yes"}:
        return True
    if normalized in {"false", "0", "no"}:
        return False
    raise ValidationError(f"Query parameter '{param_name}' must be 'true' or 'false'.")


class PatientService:
    """Encapsulates patient registration, updates, and lifecycle rules."""

    def __init__(
        self,
        repository: PatientRepository,
        appointment_repository: AppointmentRepository | None = None,
    ) -> None:
        self._repo = repository
        self._appointment_repo = appointment_repository

    def register_patient(self, payload: dict[str, Any]) -> Patient:
        """Validate input and register a new patient."""
        name = validate_non_empty_str(payload.get("name"), "name", min_length=2, max_length=120)
        email = validate_email(payload.get("email"))
        phone = validate_phone(payload.get("phone"))
        age = validate_age(payload.get("age"))
        gender = validate_gender(payload.get("gender"))
        blood_group = validate_blood_group(payload.get("blood_group"))
        medical_notes = validate_optional_str(payload.get("medical_notes"), "medical_notes")

        is_active_raw = payload.get("is_active", True)
        is_active = validate_boolean(is_active_raw, "is_active")

        if self._repo.get_by_email(email) is not None:
            raise ConflictError(f"Patient with email '{email}' is already registered.")

        now = _utc_now_iso()
        patient = Patient(
            id=str(uuid4()),
            name=name,
            email=email,
            phone=phone,
            age=age,
            gender=gender,
            blood_group=blood_group,
            medical_notes=medical_notes,
            is_active=is_active,
            created_at=now,
            updated_at=now,
        )
        return self._repo.save(patient)

    def get_patient(self, patient_id: str) -> Patient:
        """Fetch a patient by ID or raise NotFoundError."""
        cleaned_id = validate_non_empty_str(patient_id, "patient_id", max_length=64)
        patient = self._repo.get_by_id(cleaned_id)
        if patient is None:
            raise NotFoundError(f"Patient '{cleaned_id}' not found.")
        return patient

    def list_patients(
        self,
        search: str | None = None,
        active: str | None = None,
    ) -> list[Patient]:
        """List patients with optional search and active filter."""
        is_active = _parse_optional_bool_param(active, "active")
        return self._repo.list_all(search=search, is_active=is_active)

    def update_patient(self, patient_id: str, payload: dict[str, Any]) -> Patient:
        """Update mutable patient details using early validation."""
        if not payload:
            raise ValidationError("Request body must be a non-empty JSON object.")

        patient = self.get_patient(patient_id)

        if "name" in payload:
            patient.name = validate_non_empty_str(
                payload["name"], "name", min_length=2, max_length=120
            )
        if "email" in payload:
            new_email = validate_email(payload["email"])
            existing = self._repo.get_by_email(new_email)
            if existing is not None and existing.id != patient.id:
                raise ConflictError(f"Email '{new_email}' is already registered.")
            patient.email = new_email
        if "phone" in payload:
            patient.phone = validate_phone(payload["phone"])
        if "age" in payload:
            patient.age = validate_age(payload["age"])
        if "gender" in payload:
            patient.gender = validate_gender(payload["gender"])
        if "blood_group" in payload:
            patient.blood_group = validate_blood_group(payload["blood_group"])
        if "medical_notes" in payload:
            patient.medical_notes = validate_optional_str(
                payload["medical_notes"], "medical_notes"
            )
        if "is_active" in payload:
            patient.is_active = validate_boolean(payload["is_active"], "is_active")

        patient.updated_at = _utc_now_iso()
        return self._repo.save(patient)

    def delete_patient(self, patient_id: str) -> Patient:
        """Delete a patient record if they have no active upcoming appointments."""
        patient = self.get_patient(patient_id)

        if self._appointment_repo is not None:
            patient_appointments = self._appointment_repo.list_all(patient_id=patient.id)
            has_active = any(
                appt.status in {"scheduled", "confirmed"} for appt in patient_appointments
            )
            if has_active:
                raise InvalidOperationError(
                    "Cannot delete patient with active appointments. Cancel them first."
                )

        deleted = self._repo.delete(patient.id)
        if deleted is None:
            raise NotFoundError(f"Patient '{patient_id}' not found.")
        return deleted
