"""Pure, reusable validation helpers replacing duplicated inline checks."""

from __future__ import annotations

from datetime import date
import re
from typing import Any

from app.utils.response import ValidationError

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_PATTERN = re.compile(r"^\+?[\d\s\-()]{7,20}$")
TIME_SLOT_PATTERN = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")

VALID_GENDERS = {"male", "female", "other"}
VALID_BLOOD_GROUPS = {"A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"}
VALID_DAYS = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)
VALID_DAYS_LOOKUP = {day.lower(): day for day in VALID_DAYS}


def validate_non_empty_str(
    value: Any,
    field_name: str,
    min_length: int = 1,
    max_length: int = 200,
) -> str:
    """Validate that a value is a non-empty string within length bounds."""
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"Field '{field_name}' must be a non-empty string.")
    cleaned = value.strip()
    if len(cleaned) < min_length:
        raise ValidationError(
            f"Field '{field_name}' must be at least {min_length} character(s) long."
        )
    if len(cleaned) > max_length:
        raise ValidationError(
            f"Field '{field_name}' must not exceed {max_length} characters."
        )
    return cleaned


def validate_optional_str(value: Any, field_name: str, max_length: int = 500) -> str | None:
    """Validate an optional string field, returning None if omitted or empty."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValidationError(f"Field '{field_name}' must be a string.")
    cleaned = value.strip()
    if not cleaned:
        return None
    if len(cleaned) > max_length:
        raise ValidationError(
            f"Field '{field_name}' must not exceed {max_length} characters."
        )
    return cleaned


def validate_email(value: Any, field_name: str = "email") -> str:
    """Validate and normalize an email address."""
    cleaned = validate_non_empty_str(value, field_name=field_name, max_length=150).lower()
    if not EMAIL_PATTERN.match(cleaned):
        raise ValidationError("Invalid email format.")
    return cleaned


def validate_phone(value: Any, field_name: str = "phone") -> str:
    """Validate a contact phone number."""
    cleaned = validate_non_empty_str(value, field_name=field_name, max_length=25)
    digits_only = re.sub(r"\D", "", cleaned)
    if not PHONE_PATTERN.match(cleaned) or len(digits_only) < 7 or len(digits_only) > 15:
        raise ValidationError("Invalid phone number format. Provide 7 to 15 digits.")
    return cleaned


def validate_age(value: Any, field_name: str = "age") -> int:
    """Validate patient age as an integer between 0 and 120."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f"Field '{field_name}' must be an integer.")
    if value < 0 or value > 120:
        raise ValidationError("Patient age must be between 0 and 120.")
    return value


def validate_gender(value: Any, field_name: str = "gender") -> str:
    """Validate patient gender against allowed options."""
    cleaned = validate_non_empty_str(value, field_name=field_name, max_length=20).lower()
    if cleaned not in VALID_GENDERS:
        allowed = ", ".join(sorted(VALID_GENDERS))
        raise ValidationError(f"Invalid gender '{cleaned}'. Must be one of: {allowed}.")
    return cleaned


def validate_blood_group(value: Any, field_name: str = "blood_group") -> str | None:
    """Validate an optional blood group code."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValidationError(f"Field '{field_name}' must be a string.")
    cleaned = value.strip().upper()
    if not cleaned:
        return None
    if cleaned not in VALID_BLOOD_GROUPS:
        allowed = ", ".join(sorted(VALID_BLOOD_GROUPS))
        raise ValidationError(f"Invalid blood group '{cleaned}'. Allowed: {allowed}.")
    return cleaned


def validate_non_negative_int(
    value: Any,
    field_name: str,
    minimum: int = 0,
    maximum: int = 80,
) -> int:
    """Validate an integer field within inclusive bounds."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f"Field '{field_name}' must be an integer.")
    if value < minimum or value > maximum:
        raise ValidationError(
            f"Field '{field_name}' must be between {minimum} and {maximum}."
        )
    return value


def validate_non_negative_number(value: Any, field_name: str) -> float:
    """Validate a non-negative numeric amount."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"Field '{field_name}' must be a number.")
    numeric = round(float(value), 2)
    if numeric < 0:
        raise ValidationError(f"Field '{field_name}' must be non-negative.")
    return numeric


def validate_boolean(value: Any, field_name: str) -> bool:
    """Validate a strict boolean field."""
    if not isinstance(value, bool):
        raise ValidationError(f"Field '{field_name}' must be a boolean.")
    return value


def validate_appointment_date(value: Any, allow_past: bool = False) -> str:
    """Validate an ISO YYYY-MM-DD appointment date."""
    cleaned = validate_non_empty_str(value, field_name="appointment_date", max_length=10)
    try:
        parsed = date.fromisoformat(cleaned)
    except ValueError as exc:
        raise ValidationError(
            "Invalid 'appointment_date'. Expected ISO format YYYY-MM-DD."
        ) from exc

    if not allow_past and parsed < date.today():
        raise ValidationError("Appointment date cannot be in the past.")
    return parsed.isoformat()


def validate_time_slot(value: Any, field_name: str = "time_slot") -> str:
    """Validate a 24-hour HH:MM time slot."""
    cleaned = validate_non_empty_str(value, field_name=field_name, max_length=5)
    if not TIME_SLOT_PATTERN.match(cleaned):
        raise ValidationError(
            f"Invalid '{field_name}' value '{cleaned}'. Expected 24-hour HH:MM format."
        )
    return cleaned


def validate_days_of_week(value: Any, field_name: str = "available_days") -> list[str]:
    """Validate a non-empty list of unique weekday names."""
    if not isinstance(value, list) or not value:
        raise ValidationError(f"Field '{field_name}' must be a non-empty list of weekdays.")

    normalized: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise ValidationError(f"Each entry in '{field_name}' must be a weekday string.")
        canonical = VALID_DAYS_LOOKUP.get(item.strip().lower())
        if canonical is None:
            raise ValidationError(
                f"Invalid weekday '{item}'. Must be one of: {', '.join(VALID_DAYS)}."
            )
        if canonical not in normalized:
            normalized.append(canonical)
    return normalized


def validate_time_slots_list(value: Any, field_name: str = "available_slots") -> list[str]:
    """Validate a non-empty list of unique HH:MM time slots."""
    if not isinstance(value, list) or not value:
        raise ValidationError(f"Field '{field_name}' must be a non-empty list of HH:MM slots.")

    normalized: list[str] = []
    for item in value:
        slot = validate_time_slot(item, field_name=field_name)
        if slot not in normalized:
            normalized.append(slot)
    return sorted(normalized)
