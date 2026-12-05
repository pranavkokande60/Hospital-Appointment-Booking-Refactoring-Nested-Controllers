"""Patient domain model."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import StrEnum
from typing import Any


class Gender(StrEnum):
    """Supported patient gender options."""

    MALE = "male"
    FEMALE = "female"
    OTHER = "other"


@dataclass
class Patient:
    """Domain entity representing a registered hospital patient."""

    id: str
    name: str
    email: str
    phone: str
    age: int
    gender: str
    blood_group: str | None = None
    medical_notes: str | None = None
    is_active: bool = True
    created_at: str = ""
    updated_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Serialize the patient entity into a JSON-compatible dictionary."""
        return asdict(self)
