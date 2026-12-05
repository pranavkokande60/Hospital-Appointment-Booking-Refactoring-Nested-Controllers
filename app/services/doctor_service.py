"""Doctor directory, specialization, and availability management service."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from app.models.doctor import DEFAULT_AVAILABLE_DAYS, DEFAULT_AVAILABLE_SLOTS, Doctor
from app.repositories.base import DoctorRepository
from app.utils.response import ConflictError, NotFoundError, ValidationError
from app.utils.validators import (
    validate_boolean,
    validate_days_of_week,
    validate_email,
    validate_non_empty_str,
    validate_non_negative_int,
    validate_non_negative_number,
    validate_phone,
    validate_time_slots_list,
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


class DoctorService:
    """Encapsulates doctor registration, listing, and availability management."""

    def __init__(self, repository: DoctorRepository) -> None:
        self._repo = repository

    def register_doctor(self, payload: dict[str, Any]) -> Doctor:
        """Validate and create a new doctor profile."""
        name = validate_non_empty_str(payload.get("name"), "name", min_length=2, max_length=120)
        email = validate_email(payload.get("email"))
        phone = validate_phone(payload.get("phone"))
        specialization = validate_non_empty_str(
            payload.get("specialization"), "specialization", min_length=2, max_length=100
        )
        department = validate_non_empty_str(
            payload.get("department", f"{specialization} Department"),
            "department",
            min_length=2,
            max_length=120,
        )
        experience_years = validate_non_negative_int(
            payload.get("experience_years", 1), "experience_years", minimum=0, maximum=70
        )
        consultation_fee = validate_non_negative_number(
            payload.get("consultation_fee", 100.0), "consultation_fee"
        )
        available_days = (
            validate_days_of_week(payload["available_days"])
            if "available_days" in payload
            else list(DEFAULT_AVAILABLE_DAYS)
        )
        available_slots = (
            validate_time_slots_list(payload["available_slots"])
            if "available_slots" in payload
            else list(DEFAULT_AVAILABLE_SLOTS)
        )
        is_available = validate_boolean(payload.get("is_available", True), "is_available")

        if self._repo.get_by_email(email) is not None:
            raise ConflictError(f"Doctor with email '{email}' is already registered.")

        now = _utc_now_iso()
        doctor = Doctor(
            id=str(uuid4()),
            name=name,
            email=email,
            phone=phone,
            specialization=specialization,
            department=department,
            experience_years=experience_years,
            consultation_fee=consultation_fee,
            available_days=available_days,
            available_slots=available_slots,
            is_available=is_available,
            created_at=now,
            updated_at=now,
        )
        return self._repo.save(doctor)

    def get_doctor(self, doctor_id: str) -> Doctor:
        """Retrieve a doctor by ID or raise NotFoundError."""
        cleaned_id = validate_non_empty_str(doctor_id, "doctor_id", max_length=64)
        doctor = self._repo.get_by_id(cleaned_id)
        if doctor is None:
            raise NotFoundError(f"Doctor '{cleaned_id}' not found.")
        return doctor

    def list_doctors(
        self,
        specialization: str | None = None,
        available: str | None = None,
        search: str | None = None,
    ) -> list[Doctor]:
        """List doctors optionally filtered by specialization, availability, and search."""
        is_available = _parse_optional_bool_param(available, "available")
        return self._repo.list_all(
            specialization=specialization,
            is_available=is_available,
            search=search,
        )

    def list_specializations(self) -> list[str]:
        """Return all available doctor specializations."""
        return self._repo.list_specializations()

    def update_doctor(self, doctor_id: str, payload: dict[str, Any]) -> Doctor:
        """Update doctor profile and schedule fields."""
        if not payload:
            raise ValidationError("Request body must be a non-empty JSON object.")

        doctor = self.get_doctor(doctor_id)

        if "name" in payload:
            doctor.name = validate_non_empty_str(
                payload["name"], "name", min_length=2, max_length=120
            )
        if "email" in payload:
            new_email = validate_email(payload["email"])
            existing = self._repo.get_by_email(new_email)
            if existing is not None and existing.id != doctor.id:
                raise ConflictError(f"Email '{new_email}' is already registered.")
            doctor.email = new_email
        if "phone" in payload:
            doctor.phone = validate_phone(payload["phone"])
        if "specialization" in payload:
            doctor.specialization = validate_non_empty_str(
                payload["specialization"], "specialization", min_length=2, max_length=100
            )
        if "department" in payload:
            doctor.department = validate_non_empty_str(
                payload["department"], "department", min_length=2, max_length=120
            )
        if "experience_years" in payload:
            doctor.experience_years = validate_non_negative_int(
                payload["experience_years"], "experience_years", minimum=0, maximum=70
            )
        if "consultation_fee" in payload:
            doctor.consultation_fee = validate_non_negative_number(
                payload["consultation_fee"], "consultation_fee"
            )
        if "available_days" in payload:
            doctor.available_days = validate_days_of_week(payload["available_days"])
        if "available_slots" in payload:
            doctor.available_slots = validate_time_slots_list(payload["available_slots"])
        if "is_available" in payload:
            doctor.is_available = validate_boolean(payload["is_available"], "is_available")

        doctor.updated_at = _utc_now_iso()
        return self._repo.save(doctor)

    def update_availability(self, doctor_id: str, payload: dict[str, Any]) -> Doctor:
        """Update a doctor's availability flag, working days, or consultation slots."""
        if not payload:
            raise ValidationError("Request body must be a non-empty JSON object.")

        allowed_keys = {"is_available", "available_days", "available_slots"}
        if not any(key in payload for key in allowed_keys):
            raise ValidationError(
                "Provide at least one of: 'is_available', 'available_days', 'available_slots'."
            )

        doctor = self.get_doctor(doctor_id)

        if "is_available" in payload:
            doctor.is_available = validate_boolean(payload["is_available"], "is_available")
        if "available_days" in payload:
            doctor.available_days = validate_days_of_week(payload["available_days"])
        if "available_slots" in payload:
            doctor.available_slots = validate_time_slots_list(payload["available_slots"])

        doctor.updated_at = _utc_now_iso()
        return self._repo.save(doctor)
