"""SQLite implementation of DoctorRepository."""

from __future__ import annotations

import json
import sqlite3

from app.database.connection import DatabaseManager
from app.models.doctor import Doctor


class SQLiteDoctorRepository:
    """Handles all SQLite CRUD and schedule queries for doctors."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    @staticmethod
    def _row_to_doctor(row: sqlite3.Row) -> Doctor:
        return Doctor(
            id=row["id"],
            name=row["name"],
            email=row["email"],
            phone=row["phone"],
            specialization=row["specialization"],
            department=row["department"],
            experience_years=int(row["experience_years"]),
            consultation_fee=float(row["consultation_fee"]),
            available_days=json.loads(row["available_days"]),
            available_slots=json.loads(row["available_slots"]),
            is_available=bool(row["is_available"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def save(self, doctor: Doctor) -> Doctor:
        """Insert or update a doctor record."""
        query = """
            INSERT INTO doctors (
                id, name, email, phone, specialization, department,
                experience_years, consultation_fee, available_days,
                available_slots, is_available, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                name = excluded.name,
                email = excluded.email,
                phone = excluded.phone,
                specialization = excluded.specialization,
                department = excluded.department,
                experience_years = excluded.experience_years,
                consultation_fee = excluded.consultation_fee,
                available_days = excluded.available_days,
                available_slots = excluded.available_slots,
                is_available = excluded.is_available,
                updated_at = excluded.updated_at
        """
        params = (
            doctor.id,
            doctor.name,
            doctor.email,
            doctor.phone,
            doctor.specialization,
            doctor.department,
            doctor.experience_years,
            doctor.consultation_fee,
            json.dumps(doctor.available_days),
            json.dumps(doctor.available_slots),
            int(doctor.is_available),
            doctor.created_at,
            doctor.updated_at,
        )
        with self._db.session() as conn:
            conn.execute(query, params)
        return doctor

    def get_by_id(self, doctor_id: str) -> Doctor | None:
        """Retrieve a doctor by ID."""
        with self._db.session() as conn:
            row = conn.execute(
                "SELECT * FROM doctors WHERE id = ?",
                (doctor_id,),
            ).fetchone()
        return self._row_to_doctor(row) if row else None

    def get_by_email(self, email: str) -> Doctor | None:
        """Retrieve a doctor by normalized email address."""
        with self._db.session() as conn:
            row = conn.execute(
                "SELECT * FROM doctors WHERE LOWER(email) = ?",
                (email.strip().lower(),),
            ).fetchone()
        return self._row_to_doctor(row) if row else None

    def list_all(
        self,
        specialization: str | None = None,
        is_available: bool | None = None,
        search: str | None = None,
    ) -> list[Doctor]:
        """List doctors filtered by specialization, availability, and search term."""
        clauses: list[str] = []
        params: list[object] = []

        if specialization:
            clauses.append("LOWER(specialization) = ?")
            params.append(specialization.strip().lower())

        if is_available is not None:
            clauses.append("is_available = ?")
            params.append(int(is_available))

        if search:
            like_term = f"%{search.strip().lower()}%"
            clauses.append(
                "(LOWER(name) LIKE ? OR LOWER(specialization) LIKE ? OR LOWER(department) LIKE ?)"
            )
            params.extend([like_term, like_term, like_term])

        sql = "SELECT * FROM doctors"
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY name ASC"

        with self._db.session() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [self._row_to_doctor(row) for row in rows]

    def list_specializations(self) -> list[str]:
        """Return distinct sorted doctor specializations."""
        with self._db.session() as conn:
            rows = conn.execute(
                "SELECT DISTINCT specialization FROM doctors ORDER BY specialization ASC"
            ).fetchall()
        return [str(row["specialization"]) for row in rows]

    def delete(self, doctor_id: str) -> Doctor | None:
        """Delete a doctor record by ID."""
        existing = self.get_by_id(doctor_id)
        if existing is None:
            return None
        with self._db.session() as conn:
            conn.execute("DELETE FROM doctors WHERE id = ?", (doctor_id,))
        return existing
