"""Repository protocol interfaces decoupling business services from persistence."""

from __future__ import annotations

from typing import Protocol

from app.models.appointment import Appointment
from app.models.doctor import Doctor
from app.models.patient import Patient


class PatientRepository(Protocol):
    """Data-access contract for Patient persistence."""

    def save(self, patient: Patient) -> Patient: ...

    def get_by_id(self, patient_id: str) -> Patient | None: ...

    def get_by_email(self, email: str) -> Patient | None: ...

    def list_all(
        self,
        search: str | None = None,
        is_active: bool | None = None,
    ) -> list[Patient]: ...

    def delete(self, patient_id: str) -> Patient | None: ...


class DoctorRepository(Protocol):
    """Data-access contract for Doctor persistence."""

    def save(self, doctor: Doctor) -> Doctor: ...

    def get_by_id(self, doctor_id: str) -> Doctor | None: ...

    def get_by_email(self, email: str) -> Doctor | None: ...

    def list_all(
        self,
        specialization: str | None = None,
        is_available: bool | None = None,
        search: str | None = None,
    ) -> list[Doctor]: ...

    def list_specializations(self) -> list[str]: ...

    def delete(self, doctor_id: str) -> Doctor | None: ...


class AppointmentRepository(Protocol):
    """Data-access contract for Appointment persistence and conflict queries."""

    def save(self, appointment: Appointment) -> Appointment: ...

    def get_by_id(self, appointment_id: str) -> Appointment | None: ...

    def list_all(
        self,
        patient_id: str | None = None,
        doctor_id: str | None = None,
        status: str | None = None,
        appointment_date: str | None = None,
    ) -> list[Appointment]: ...

    def find_active_doctor_slot(
        self,
        doctor_id: str,
        appointment_date: str,
        time_slot: str,
        exclude_appointment_id: str | None = None,
    ) -> Appointment | None: ...

    def find_active_patient_slot(
        self,
        patient_id: str,
        appointment_date: str,
        time_slot: str,
        exclude_appointment_id: str | None = None,
    ) -> Appointment | None: ...

    def count_by_status(self) -> dict[str, int]: ...
