"""Appointment domain model and explicit status transition rules."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import StrEnum
from typing import Any


class AppointmentStatus(StrEnum):
    """Lifecycle states for a hospital appointment."""

    SCHEDULED = "scheduled"
    CONFIRMED = "confirmed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    NO_SHOW = "no_show"


ACTIVE_BOOKING_STATUSES: set[AppointmentStatus] = {
    AppointmentStatus.SCHEDULED,
    AppointmentStatus.CONFIRMED,
}

CANCELLABLE_STATUSES: set[AppointmentStatus] = {
    AppointmentStatus.SCHEDULED,
    AppointmentStatus.CONFIRMED,
}

ALLOWED_STATUS_TRANSITIONS: dict[AppointmentStatus, set[AppointmentStatus]] = {
    AppointmentStatus.SCHEDULED: {
        AppointmentStatus.CONFIRMED,
        AppointmentStatus.COMPLETED,
        AppointmentStatus.CANCELLED,
        AppointmentStatus.NO_SHOW,
    },
    AppointmentStatus.CONFIRMED: {
        AppointmentStatus.COMPLETED,
        AppointmentStatus.CANCELLED,
        AppointmentStatus.NO_SHOW,
    },
    AppointmentStatus.COMPLETED: set(),
    AppointmentStatus.CANCELLED: set(),
    AppointmentStatus.NO_SHOW: set(),
}


@dataclass
class Appointment:
    """Domain entity representing a scheduled hospital appointment."""

    id: str
    patient_id: str
    doctor_id: str
    appointment_date: str
    time_slot: str
    reason: str
    status: str = AppointmentStatus.SCHEDULED.value
    notes: str | None = None
    cancellation_reason: str | None = None
    patient_name: str | None = None
    doctor_name: str | None = None
    doctor_specialization: str | None = None
    created_at: str = ""
    updated_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Serialize the appointment entity into a JSON-compatible dictionary."""
        return asdict(self)
