"""Doctor domain model and schedule defaults."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

DEFAULT_AVAILABLE_DAYS: list[str] = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
]

DEFAULT_AVAILABLE_SLOTS: list[str] = [
    "09:00",
    "09:30",
    "10:00",
    "10:30",
    "11:00",
    "11:30",
    "14:00",
    "14:30",
    "15:00",
    "15:30",
    "16:00",
]


@dataclass
class Doctor:
    """Domain entity representing a hospital physician and their schedule."""

    id: str
    name: str
    email: str
    phone: str
    specialization: str
    department: str
    experience_years: int = 1
    consultation_fee: float = 100.0
    available_days: list[str] = field(default_factory=lambda: list(DEFAULT_AVAILABLE_DAYS))
    available_slots: list[str] = field(default_factory=lambda: list(DEFAULT_AVAILABLE_SLOTS))
    is_available: bool = True
    created_at: str = ""
    updated_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Serialize the doctor entity into a JSON-compatible dictionary."""
        return asdict(self)
