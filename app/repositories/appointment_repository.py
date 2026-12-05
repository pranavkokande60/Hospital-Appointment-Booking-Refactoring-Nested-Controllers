"""SQLite implementation of AppointmentRepository."""

from __future__ import annotations

import sqlite3

from app.database.connection import DatabaseManager
from app.models.appointment import ACTIVE_BOOKING_STATUSES, Appointment

_APPOINTMENT_SELECT = """
    SELECT
        a.*,
        p.name AS patient_name,
        d.name AS doctor_name,
        d.specialization AS doctor_specialization
    FROM appointments a
    LEFT JOIN patients p ON a.patient_id = p.id
    LEFT JOIN doctors d ON a.doctor_id = d.id
"""


class SQLiteAppointmentRepository:
    """Handles all SQLite operations and conflict queries for appointments."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    @staticmethod
    def _row_to_appointment(row: sqlite3.Row) -> Appointment:
        keys = row.keys()
        return Appointment(
            id=row["id"],
            patient_id=row["patient_id"],
            doctor_id=row["doctor_id"],
            appointment_date=row["appointment_date"],
            time_slot=row["time_slot"],
            reason=row["reason"],
            status=row["status"],
            notes=row["notes"],
            cancellation_reason=row["cancellation_reason"],
            patient_name=row["patient_name"] if "patient_name" in keys else None,
            doctor_name=row["doctor_name"] if "doctor_name" in keys else None,
            doctor_specialization=(
                row["doctor_specialization"] if "doctor_specialization" in keys else None
            ),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def save(self, appointment: Appointment) -> Appointment:
        """Insert or update an appointment record and return enriched entity."""
        query = """
            INSERT INTO appointments (
                id, patient_id, doctor_id, appointment_date, time_slot,
                reason, notes, cancellation_reason, status, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                patient_id = excluded.patient_id,
                doctor_id = excluded.doctor_id,
                appointment_date = excluded.appointment_date,
                time_slot = excluded.time_slot,
                reason = excluded.reason,
                notes = excluded.notes,
                cancellation_reason = excluded.cancellation_reason,
                status = excluded.status,
                updated_at = excluded.updated_at
        """
        params = (
            appointment.id,
            appointment.patient_id,
            appointment.doctor_id,
            appointment.appointment_date,
            appointment.time_slot,
            appointment.reason,
            appointment.notes,
            appointment.cancellation_reason,
            appointment.status,
            appointment.created_at,
            appointment.updated_at,
        )
        with self._db.session() as conn:
            conn.execute(query, params)
        return self.get_by_id(appointment.id) or appointment

    def get_by_id(self, appointment_id: str) -> Appointment | None:
        """Retrieve an appointment joined with patient and doctor metadata."""
        with self._db.session() as conn:
            row = conn.execute(
                f"{_APPOINTMENT_SELECT} WHERE a.id = ?",
                (appointment_id,),
            ).fetchone()
        return self._row_to_appointment(row) if row else None

    def list_all(
        self,
        patient_id: str | None = None,
        doctor_id: str | None = None,
        status: str | None = None,
        appointment_date: str | None = None,
    ) -> list[Appointment]:
        """List appointments matching optional filter criteria."""
        clauses: list[str] = []
        params: list[object] = []

        if patient_id:
            clauses.append("a.patient_id = ?")
            params.append(patient_id)
        if doctor_id:
            clauses.append("a.doctor_id = ?")
            params.append(doctor_id)
        if status:
            clauses.append("a.status = ?")
            params.append(status)
        if appointment_date:
            clauses.append("a.appointment_date = ?")
            params.append(appointment_date)

        sql = _APPOINTMENT_SELECT
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY a.appointment_date ASC, a.time_slot ASC, a.created_at DESC"

        with self._db.session() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [self._row_to_appointment(row) for row in rows]

    def _find_active_conflict(
        self,
        column: str,
        entity_id: str,
        appointment_date: str,
        time_slot: str,
        exclude_appointment_id: str | None = None,
    ) -> Appointment | None:
        active_statuses = tuple(status.value for status in ACTIVE_BOOKING_STATUSES)
        placeholders = ", ".join("?" for _ in active_statuses)
        params: list[object] = [entity_id, appointment_date, time_slot, *active_statuses]

        sql = (
            f"{_APPOINTMENT_SELECT} "
            f"WHERE a.{column} = ? AND a.appointment_date = ? "
            f"AND a.time_slot = ? AND a.status IN ({placeholders})"
        )
        if exclude_appointment_id:
            sql += " AND a.id != ?"
            params.append(exclude_appointment_id)

        with self._db.session() as conn:
            row = conn.execute(sql, params).fetchone()
        return self._row_to_appointment(row) if row else None

    def find_active_doctor_slot(
        self,
        doctor_id: str,
        appointment_date: str,
        time_slot: str,
        exclude_appointment_id: str | None = None,
    ) -> Appointment | None:
        """Check whether a doctor already has an active appointment in a date/slot."""
        return self._find_active_conflict(
            column="doctor_id",
            entity_id=doctor_id,
            appointment_date=appointment_date,
            time_slot=time_slot,
            exclude_appointment_id=exclude_appointment_id,
        )

    def find_active_patient_slot(
        self,
        patient_id: str,
        appointment_date: str,
        time_slot: str,
        exclude_appointment_id: str | None = None,
    ) -> Appointment | None:
        """Check whether a patient already has an active appointment in a date/slot."""
        return self._find_active_conflict(
            column="patient_id",
            entity_id=patient_id,
            appointment_date=appointment_date,
            time_slot=time_slot,
            exclude_appointment_id=exclude_appointment_id,
        )

    def count_by_status(self) -> dict[str, int]:
        """Return aggregate appointment counts grouped by status."""
        with self._db.session() as conn:
            rows = conn.execute(
                "SELECT status, COUNT(*) AS total FROM appointments GROUP BY status"
            ).fetchall()
        return {str(row["status"]): int(row["total"]) for row in rows}
