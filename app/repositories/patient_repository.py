"""SQLite implementation of PatientRepository."""

from __future__ import annotations

import sqlite3

from app.database.connection import DatabaseManager
from app.models.patient import Patient


class SQLitePatientRepository:
    """Handles all SQLite CRUD and query operations for patients."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    @staticmethod
    def _row_to_patient(row: sqlite3.Row) -> Patient:
        return Patient(
            id=row["id"],
            name=row["name"],
            email=row["email"],
            phone=row["phone"],
            age=int(row["age"]),
            gender=row["gender"],
            blood_group=row["blood_group"],
            medical_notes=row["medical_notes"],
            is_active=bool(row["is_active"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def save(self, patient: Patient) -> Patient:
        """Insert or update a patient record."""
        query = """
            INSERT INTO patients (
                id, name, email, phone, age, gender,
                blood_group, medical_notes, is_active, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                name = excluded.name,
                email = excluded.email,
                phone = excluded.phone,
                age = excluded.age,
                gender = excluded.gender,
                blood_group = excluded.blood_group,
                medical_notes = excluded.medical_notes,
                is_active = excluded.is_active,
                updated_at = excluded.updated_at
        """
        params = (
            patient.id,
            patient.name,
            patient.email,
            patient.phone,
            patient.age,
            patient.gender,
            patient.blood_group,
            patient.medical_notes,
            int(patient.is_active),
            patient.created_at,
            patient.updated_at,
        )
        with self._db.session() as conn:
            conn.execute(query, params)
        return patient

    def get_by_id(self, patient_id: str) -> Patient | None:
        """Retrieve a patient by ID."""
        with self._db.session() as conn:
            row = conn.execute(
                "SELECT * FROM patients WHERE id = ?",
                (patient_id,),
            ).fetchone()
        return self._row_to_patient(row) if row else None

    def get_by_email(self, email: str) -> Patient | None:
        """Retrieve a patient by normalized email address."""
        with self._db.session() as conn:
            row = conn.execute(
                "SELECT * FROM patients WHERE LOWER(email) = ?",
                (email.strip().lower(),),
            ).fetchone()
        return self._row_to_patient(row) if row else None

    def list_all(
        self,
        search: str | None = None,
        is_active: bool | None = None,
    ) -> list[Patient]:
        """List patients with optional search and active-status filters."""
        clauses: list[str] = []
        params: list[object] = []

        if is_active is not None:
            clauses.append("is_active = ?")
            params.append(int(is_active))

        if search:
            like_term = f"%{search.strip().lower()}%"
            clauses.append("(LOWER(name) LIKE ? OR LOWER(email) LIKE ? OR LOWER(phone) LIKE ?)")
            params.extend([like_term, like_term, like_term])

        sql = "SELECT * FROM patients"
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY created_at DESC"

        with self._db.session() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [self._row_to_patient(row) for row in rows]

    def delete(self, patient_id: str) -> Patient | None:
        """Delete a patient record by ID and return the deleted entity if found."""
        existing = self.get_by_id(patient_id)
        if existing is None:
            return None
        with self._db.session() as conn:
            conn.execute("DELETE FROM patients WHERE id = ?", (patient_id,))
        return existing
