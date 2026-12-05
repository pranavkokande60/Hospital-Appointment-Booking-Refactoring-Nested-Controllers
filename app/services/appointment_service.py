"""Appointment booking, conflict detection, cancellation, and status tracking service."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any
from uuid import uuid4

from app.models.appointment import (
    ACTIVE_BOOKING_STATUSES,
    ALLOWED_STATUS_TRANSITIONS,
    CANCELLABLE_STATUSES,
    Appointment,
    AppointmentStatus,
)
from app.repositories.base import AppointmentRepository
from app.services.doctor_service import DoctorService
from app.services.patient_service import PatientService
from app.utils.response import (
    ConflictError,
    InvalidOperationError,
    NotFoundError,
    ValidationError,
)
from app.utils.validators import (
    validate_appointment_date,
    validate_non_empty_str,
    validate_optional_str,
    validate_time_slot,
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _parse_status(status_value: Any) -> AppointmentStatus:
    """Parse and validate an AppointmentStatus value."""
    if not isinstance(status_value, str) or not status_value.strip():
        raise ValidationError("Field 'status' must be a non-empty string.")
    cleaned = status_value.strip().lower()
    try:
        return AppointmentStatus(cleaned)
    except ValueError as exc:
        valid_values = ", ".join(s.value for s in AppointmentStatus)
        raise ValidationError(
            f"Invalid appointment status '{cleaned}'. Must be one of: {valid_values}."
        ) from exc


class AppointmentService:
    """Coordinates appointment scheduling, conflict guards, and lifecycle transitions."""

    def __init__(
        self,
        repository: AppointmentRepository,
        patient_service: PatientService,
        doctor_service: DoctorService,
    ) -> None:
        self._repo = repository
        self._patient_service = patient_service
        self._doctor_service = doctor_service

    def book_appointment(self, payload: dict[str, Any]) -> Appointment:
        """Book a conflict-free appointment after validating patient, doctor, and slot."""
        patient_id = validate_non_empty_str(payload.get("patient_id"), "patient_id", max_length=64)
        doctor_id = validate_non_empty_str(payload.get("doctor_id"), "doctor_id", max_length=64)
        appointment_date = validate_appointment_date(payload.get("appointment_date"), allow_past=False)
        time_slot = validate_time_slot(payload.get("time_slot"))
        reason = validate_non_empty_str(payload.get("reason"), "reason", min_length=3, max_length=300)
        notes = validate_optional_str(payload.get("notes"), "notes")

        patient = self._patient_service.get_patient(patient_id)
        if not patient.is_active:
            raise InvalidOperationError("Inactive patients cannot book appointments.")

        doctor = self._doctor_service.get_doctor(doctor_id)
        if not doctor.is_available:
            raise InvalidOperationError(
                f"{doctor.name} is currently unavailable for appointments."
            )

        weekday = date.fromisoformat(appointment_date).strftime("%A")
        if weekday not in doctor.available_days:
            raise InvalidOperationError(
                f"{doctor.name} does not hold consultations on {weekday}."
            )

        if time_slot not in doctor.available_slots:
            raise InvalidOperationError(
                f"Time slot '{time_slot}' is not within {doctor.name}'s schedule."
            )

        self._ensure_no_booking_conflicts(
            patient_id=patient.id,
            doctor_id=doctor.id,
            appointment_date=appointment_date,
            time_slot=time_slot,
        )

        now = _utc_now_iso()
        appointment = Appointment(
            id=str(uuid4()),
            patient_id=patient.id,
            doctor_id=doctor.id,
            appointment_date=appointment_date,
            time_slot=time_slot,
            reason=reason,
            notes=notes,
            status=AppointmentStatus.SCHEDULED.value,
            created_at=now,
            updated_at=now,
        )
        return self._repo.save(appointment)

    def _ensure_no_booking_conflicts(
        self,
        patient_id: str,
        doctor_id: str,
        appointment_date: str,
        time_slot: str,
    ) -> None:
        """Reject duplicate bookings, doctor double-bookings, and patient overlaps."""
        doctor_booking = self._repo.find_active_doctor_slot(
            doctor_id=doctor_id,
            appointment_date=appointment_date,
            time_slot=time_slot,
        )
        if doctor_booking is not None:
            if doctor_booking.patient_id == patient_id:
                raise ConflictError(
                    "Duplicate appointment: patient already has an active booking with this doctor "
                    f"on {appointment_date} at {time_slot}."
                )
            raise ConflictError(
                f"Doctor is already booked on {appointment_date} at {time_slot}."
            )

        patient_booking = self._repo.find_active_patient_slot(
            patient_id=patient_id,
            appointment_date=appointment_date,
            time_slot=time_slot,
        )
        if patient_booking is not None:
            raise ConflictError(
                f"Patient already has another active appointment on {appointment_date} at {time_slot}."
            )

    def get_doctor_slots_for_date(self, doctor_id: str, appointment_date: str) -> dict[str, Any]:
        """Compute available vs booked time slots for a doctor on a specific date."""
        doctor = self._doctor_service.get_doctor(doctor_id)
        normalized_date = validate_appointment_date(appointment_date, allow_past=True)
        weekday = date.fromisoformat(normalized_date).strftime("%A")
        works_on_day = weekday in doctor.available_days

        active_status_values = {status.value for status in ACTIVE_BOOKING_STATUSES}
        day_appointments = self._repo.list_all(
            doctor_id=doctor.id,
            appointment_date=normalized_date,
        )
        booked_slots = sorted(
            {
                appt.time_slot
                for appt in day_appointments
                if appt.status in active_status_values
            }
        )

        if not doctor.is_available or not works_on_day:
            available_slots: list[str] = []
        else:
            booked_set = set(booked_slots)
            available_slots = [slot for slot in doctor.available_slots if slot not in booked_set]

        return {
            "doctor_id": doctor.id,
            "doctor_name": doctor.name,
            "date": normalized_date,
            "weekday": weekday,
            "is_available": doctor.is_available,
            "works_on_day": works_on_day,
            "all_slots": doctor.available_slots,
            "booked_slots": booked_slots,
            "available_slots": available_slots,
        }

    def get_appointment(self, appointment_id: str) -> Appointment:
        """Fetch an appointment by ID or raise NotFoundError."""
        cleaned_id = validate_non_empty_str(appointment_id, "appointment_id", max_length=64)
        appointment = self._repo.get_by_id(cleaned_id)
        if appointment is None:
            raise NotFoundError(f"Appointment '{cleaned_id}' not found.")
        return appointment

    def list_appointments(
        self,
        patient_id: str | None = None,
        doctor_id: str | None = None,
        status: str | None = None,
        appointment_date: str | None = None,
    ) -> list[Appointment]:
        """List appointments with optional patient, doctor, status, and date filters."""
        parsed_status = _parse_status(status).value if status else None
        parsed_date = (
            validate_appointment_date(appointment_date, allow_past=True)
            if appointment_date
            else None
        )
        return self._repo.list_all(
            patient_id=patient_id,
            doctor_id=doctor_id,
            status=parsed_status,
            appointment_date=parsed_date,
        )

    def update_appointment_status(
        self,
        appointment_id: str,
        status_value: Any,
        cancellation_reason: Any = None,
    ) -> Appointment:
        """Transition an appointment along allowed lifecycle states."""
        appointment = self.get_appointment(appointment_id)
        target_status = _parse_status(status_value)
        current_status = AppointmentStatus(appointment.status)

        allowed_targets = ALLOWED_STATUS_TRANSITIONS[current_status]
        if target_status not in allowed_targets:
            raise InvalidOperationError(
                f"Cannot transition appointment from '{current_status.value}' "
                f"to '{target_status.value}'."
            )

        if target_status == AppointmentStatus.CANCELLED:
            appointment.cancellation_reason = validate_optional_str(
                cancellation_reason, "cancellation_reason", max_length=300
            )

        appointment.status = target_status.value
        appointment.updated_at = _utc_now_iso()
        return self._repo.save(appointment)

    def cancel_appointment(
        self,
        appointment_id: str,
        cancellation_reason: Any = None,
    ) -> Appointment:
        """Cancel a scheduled or confirmed appointment."""
        appointment = self.get_appointment(appointment_id)
        current_status = AppointmentStatus(appointment.status)

        if current_status not in CANCELLABLE_STATUSES:
            raise InvalidOperationError(
                f"Cannot cancel appointment with status '{current_status.value}'."
            )

        appointment.status = AppointmentStatus.CANCELLED.value
        appointment.cancellation_reason = validate_optional_str(
            cancellation_reason, "cancellation_reason", max_length=300
        )
        appointment.updated_at = _utc_now_iso()
        return self._repo.save(appointment)

    def get_dashboard_summary(self) -> dict[str, Any]:
        """Compute real-time hospital summary statistics for the dashboard."""
        patients = self._patient_service.list_patients()
        doctors = self._doctor_service.list_doctors()
        status_counts = self._repo.count_by_status()

        scheduled = status_counts.get(AppointmentStatus.SCHEDULED.value, 0)
        confirmed = status_counts.get(AppointmentStatus.CONFIRMED.value, 0)
        completed = status_counts.get(AppointmentStatus.COMPLETED.value, 0)
        cancelled = status_counts.get(AppointmentStatus.CANCELLED.value, 0)
        no_show = status_counts.get(AppointmentStatus.NO_SHOW.value, 0)
        total_appointments = scheduled + confirmed + completed + cancelled + no_show

        return {
            "patients": {
                "total": len(patients),
                "active": sum(1 for p in patients if p.is_active),
            },
            "doctors": {
                "total": len(doctors),
                "available": sum(1 for d in doctors if d.is_available),
                "specializations": self._doctor_service.list_specializations(),
            },
            "appointments": {
                "total": total_appointments,
                "active": scheduled + confirmed,
                "scheduled": scheduled,
                "confirmed": confirmed,
                "completed": completed,
                "cancelled": cancelled,
                "no_show": no_show,
            },
        }
