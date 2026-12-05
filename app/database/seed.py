"""Idempotent demo data seeder for hospital doctors, patients, and appointments."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from app.models.appointment import Appointment, AppointmentStatus
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.repositories.base import (
    AppointmentRepository,
    DoctorRepository,
    PatientRepository,
)


def _next_weekday(start: date, target_weekdays: set[int]) -> date:
    """Return the next date on or after `start + 1 day` falling on a target weekday."""
    candidate = start + timedelta(days=1)
    while candidate.weekday() not in target_weekdays:
        candidate += timedelta(days=1)
    return candidate


def seed_initial_data(
    patient_repo: PatientRepository,
    doctor_repo: DoctorRepository,
    appointment_repo: AppointmentRepository,
) -> None:
    """Populate realistic hospital records when the database is empty."""
    if doctor_repo.list_all() or patient_repo.list_all():
        return

    now = datetime.now(timezone.utc).isoformat()
    weekdays_mon_fri = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    weekdays_tue_sat = ["Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]

    doctors = [
        Doctor(
            id="doc-cardio-01",
            name="Dr. Elena Vance",
            email="elena.vance@carepulse.org",
            phone="+1-555-201-1001",
            specialization="Cardiology",
            department="Heart & Vascular Center",
            experience_years=14,
            consultation_fee=180.0,
            available_days=weekdays_mon_fri,
            available_slots=["09:00", "09:30", "10:00", "11:00", "14:00", "15:00"],
            is_available=True,
            created_at=now,
            updated_at=now,
        ),
        Doctor(
            id="doc-neuro-02",
            name="Dr. Marcus Chen",
            email="marcus.chen@carepulse.org",
            phone="+1-555-201-1002",
            specialization="Neurology",
            department="Neurosciences Institute",
            experience_years=11,
            consultation_fee=200.0,
            available_days=weekdays_mon_fri,
            available_slots=["09:30", "10:30", "11:30", "14:30", "15:30", "16:00"],
            is_available=True,
            created_at=now,
            updated_at=now,
        ),
        Doctor(
            id="doc-ortho-03",
            name="Dr. Priya Nair",
            email="priya.nair@carepulse.org",
            phone="+1-555-201-1003",
            specialization="Orthopedics",
            department="Bone & Joint Care",
            experience_years=9,
            consultation_fee=150.0,
            available_days=weekdays_tue_sat,
            available_slots=["09:00", "10:00", "11:00", "14:00", "15:00", "16:00"],
            is_available=True,
            created_at=now,
            updated_at=now,
        ),
        Doctor(
            id="doc-peds-04",
            name="Dr. Sofia Alvarez",
            email="sofia.alvarez@carepulse.org",
            phone="+1-555-201-1004",
            specialization="Pediatrics",
            department="Children's Health Wing",
            experience_years=12,
            consultation_fee=120.0,
            available_days=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
            available_slots=["09:00", "09:30", "10:30", "11:30", "14:00", "15:30"],
            is_available=True,
            created_at=now,
            updated_at=now,
        ),
        Doctor(
            id="doc-derm-05",
            name="Dr. Liam O'Connor",
            email="liam.oconnor@carepulse.org",
            phone="+1-555-201-1005",
            specialization="Dermatology",
            department="Skin & Allergy Clinic",
            experience_years=8,
            consultation_fee=135.0,
            available_days=weekdays_mon_fri,
            available_slots=["10:00", "10:30", "11:00", "14:30", "15:00"],
            is_available=True,
            created_at=now,
            updated_at=now,
        ),
        Doctor(
            id="doc-gen-06",
            name="Dr. Hannah Brooks",
            email="hannah.brooks@carepulse.org",
            phone="+1-555-201-1006",
            specialization="General Medicine",
            department="Outpatient Primary Care",
            experience_years=10,
            consultation_fee=95.0,
            available_days=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
            available_slots=["09:00", "09:30", "10:00", "11:00", "14:00", "14:30", "16:00"],
            is_available=False,
            created_at=now,
            updated_at=now,
        ),
    ]

    patients = [
        Patient(
            id="pat-001",
            name="Aarav Sharma",
            email="aarav.sharma@example.com",
            phone="+1-555-310-4401",
            age=34,
            gender="male",
            blood_group="O+",
            medical_notes="Mild seasonal allergies",
            is_active=True,
            created_at=now,
            updated_at=now,
        ),
        Patient(
            id="pat-002",
            name="Maya Lin",
            email="maya.lin@example.com",
            phone="+1-555-310-4402",
            age=29,
            gender="female",
            blood_group="A+",
            medical_notes="Annual cardiac screening",
            is_active=True,
            created_at=now,
            updated_at=now,
        ),
        Patient(
            id="pat-003",
            name="Daniel Carter",
            email="daniel.carter@example.com",
            phone="+1-555-310-4403",
            age=47,
            gender="male",
            blood_group="B-",
            medical_notes="Post-knee physiotherapy follow-up",
            is_active=True,
            created_at=now,
            updated_at=now,
        ),
    ]

    for doc in doctors:
        doctor_repo.save(doc)
    for pat in patients:
        patient_repo.save(pat)

    next_mon_fri = _next_weekday(date.today(), {0, 1, 2, 3, 4}).isoformat()
    next_tue_sat = _next_weekday(date.today(), {1, 2, 3, 4, 5}).isoformat()

    appointments = [
        Appointment(
            id="apt-1001",
            patient_id="pat-001",
            doctor_id="doc-cardio-01",
            appointment_date=next_mon_fri,
            time_slot="09:00",
            reason="Routine blood pressure & ECG review",
            notes="Morning fasting checkup",
            status=AppointmentStatus.CONFIRMED.value,
            created_at=now,
            updated_at=now,
        ),
        Appointment(
            id="apt-1002",
            patient_id="pat-002",
            doctor_id="doc-neuro-02",
            appointment_date=next_mon_fri,
            time_slot="10:30",
            reason="Migraine consultation",
            notes="Bring previous MRI summary",
            status=AppointmentStatus.SCHEDULED.value,
            created_at=now,
            updated_at=now,
        ),
        Appointment(
            id="apt-1003",
            patient_id="pat-003",
            doctor_id="doc-ortho-03",
            appointment_date=next_tue_sat,
            time_slot="14:00",
            reason="Knee joint mobility follow-up",
            notes=None,
            status=AppointmentStatus.SCHEDULED.value,
            created_at=now,
            updated_at=now,
        ),
    ]

    for appt in appointments:
        appointment_repo.save(appt)
