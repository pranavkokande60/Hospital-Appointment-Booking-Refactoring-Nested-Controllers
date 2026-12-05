"""Domain model exports."""

from app.models.appointment import (
    ACTIVE_BOOKING_STATUSES,
    ALLOWED_STATUS_TRANSITIONS,
    CANCELLABLE_STATUSES,
    Appointment,
    AppointmentStatus,
)
from app.models.doctor import DEFAULT_AVAILABLE_DAYS, DEFAULT_AVAILABLE_SLOTS, Doctor
from app.models.patient import Gender, Patient

__all__ = [
    "ACTIVE_BOOKING_STATUSES",
    "ALLOWED_STATUS_TRANSITIONS",
    "Appointment",
    "AppointmentStatus",
    "CANCELLABLE_STATUSES",
    "DEFAULT_AVAILABLE_DAYS",
    "DEFAULT_AVAILABLE_SLOTS",
    "Doctor",
    "Gender",
    "Patient",
]
