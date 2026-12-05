"""Comprehensive tests for appointment booking, conflicts, cancellation, and status tracking."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from flask.testing import FlaskClient

from tests.conftest import next_weekday_iso


def test_successful_appointment_booking_and_summary(
    client: FlaskClient,
    sample_patient: dict[str, Any],
    sample_doctor: dict[str, Any],
) -> None:
    monday = next_weekday_iso(0)
    response = client.post(
        "/api/appointments",
        json={
            "patient_id": sample_patient["id"],
            "doctor_id": sample_doctor["id"],
            "appointment_date": monday,
            "time_slot": "10:00",
            "reason": "Routine ECG & heart consultation",
            "notes": "Patient prefers morning slot",
        },
    )
    assert response.status_code == 201
    body = response.get_json()
    assert body["success"] is True
    appt = body["data"]
    assert appt["status"] == "scheduled"
    assert appt["patient_name"] == sample_patient["name"]
    assert appt["doctor_name"] == sample_doctor["name"]
    assert appt["doctor_specialization"] == "Cardiology"

    summary_res = client.get("/api/dashboard/summary")
    assert summary_res.status_code == 200
    summary = summary_res.get_json()["data"]
    assert summary["appointments"]["scheduled"] == 1
    assert summary["appointments"]["active"] == 1


def test_booking_with_unavailable_doctor_rejected(
    client: FlaskClient,
    sample_patient: dict[str, Any],
    unavailable_doctor: dict[str, Any],
) -> None:
    response = client.post(
        "/api/appointments",
        json={
            "patient_id": sample_patient["id"],
            "doctor_id": unavailable_doctor["id"],
            "appointment_date": next_weekday_iso(0),
            "time_slot": "09:00",
            "reason": "Migraine consultation",
        },
    )
    assert response.status_code == 400
    body = response.get_json()
    assert body["error"]["code"] == "INVALID_OPERATION"
    assert "unavailable" in body["error"]["message"].lower()


def test_booking_outside_doctor_days_or_slots_rejected(
    client: FlaskClient,
    sample_patient: dict[str, Any],
    sample_doctor: dict[str, Any],
) -> None:
    # Doctor works Mon-Fri, not Sunday
    sunday_res = client.post(
        "/api/appointments",
        json={
            "patient_id": sample_patient["id"],
            "doctor_id": sample_doctor["id"],
            "appointment_date": next_weekday_iso(6),
            "time_slot": "09:00",
            "reason": "Sunday checkup",
        },
    )
    assert sunday_res.status_code == 400
    assert sunday_res.get_json()["error"]["code"] == "INVALID_OPERATION"

    # Slot 18:30 is not in doctor's available_slots
    bad_slot_res = client.post(
        "/api/appointments",
        json={
            "patient_id": sample_patient["id"],
            "doctor_id": sample_doctor["id"],
            "appointment_date": next_weekday_iso(0),
            "time_slot": "18:30",
            "reason": "Late evening visit",
        },
    )
    assert bad_slot_res.status_code == 400
    assert bad_slot_res.get_json()["error"]["code"] == "INVALID_OPERATION"


def test_duplicate_and_conflicting_appointments_prevented(
    client: FlaskClient,
    sample_patient: dict[str, Any],
    sample_doctor: dict[str, Any],
) -> None:
    monday = next_weekday_iso(0)

    # Initial booking succeeds
    first = client.post(
        "/api/appointments",
        json={
            "patient_id": sample_patient["id"],
            "doctor_id": sample_doctor["id"],
            "appointment_date": monday,
            "time_slot": "11:00",
            "reason": "First visit",
        },
    )
    assert first.status_code == 201

    # 1) Exact duplicate appointment (same patient + same doctor + same date & slot)
    duplicate = client.post(
        "/api/appointments",
        json={
            "patient_id": sample_patient["id"],
            "doctor_id": sample_doctor["id"],
            "appointment_date": monday,
            "time_slot": "11:00",
            "reason": "Duplicate booking attempt",
        },
    )
    assert duplicate.status_code == 409
    assert duplicate.get_json()["error"]["code"] == "CONFLICT_ERROR"
    assert "duplicate" in duplicate.get_json()["error"]["message"].lower()

    # 2) Doctor conflict (different patient tries to book same doctor, date & slot)
    other_patient = client.post(
        "/api/patients",
        json={
            "name": "Brian Lee",
            "email": "brian.lee@example.com",
            "phone": "+1-555-310-2222",
            "age": 40,
            "gender": "male",
        },
    ).get_json()["data"]

    doctor_conflict = client.post(
        "/api/appointments",
        json={
            "patient_id": other_patient["id"],
            "doctor_id": sample_doctor["id"],
            "appointment_date": monday,
            "time_slot": "11:00",
            "reason": "Conflicting patient visit",
        },
    )
    assert doctor_conflict.status_code == 409
    assert doctor_conflict.get_json()["error"]["code"] == "CONFLICT_ERROR"

    # 3) Patient conflict (same patient tries to book a different doctor at same date & slot)
    other_doctor = client.post(
        "/api/doctors",
        json={
            "name": "Dr. Sofia Alvarez",
            "email": "sofia.alvarez@hospital.org",
            "phone": "+1-555-201-5099",
            "specialization": "Dermatology",
            "available_days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
            "available_slots": ["11:00", "15:00"],
        },
    ).get_json()["data"]

    patient_conflict = client.post(
        "/api/appointments",
        json={
            "patient_id": sample_patient["id"],
            "doctor_id": other_doctor["id"],
            "appointment_date": monday,
            "time_slot": "11:00",
            "reason": "Overlapping appointment",
        },
    )
    assert patient_conflict.status_code == 409
    assert patient_conflict.get_json()["error"]["code"] == "CONFLICT_ERROR"


def test_appointment_cancellation_frees_slot_for_rebooking(
    client: FlaskClient,
    sample_patient: dict[str, Any],
    sample_doctor: dict[str, Any],
) -> None:
    monday = next_weekday_iso(0)
    booked = client.post(
        "/api/appointments",
        json={
            "patient_id": sample_patient["id"],
            "doctor_id": sample_doctor["id"],
            "appointment_date": monday,
            "time_slot": "14:00",
            "reason": "Initial consultation",
        },
    ).get_json()["data"]

    cancel_res = client.delete(
        f"/api/appointments/{booked['id']}",
        json={"cancellation_reason": "Patient requested reschedule"},
    )
    assert cancel_res.status_code == 200
    cancelled = cancel_res.get_json()["data"]
    assert cancelled["status"] == "cancelled"
    assert cancelled["cancellation_reason"] == "Patient requested reschedule"

    # Double cancellation must fail
    double_cancel = client.delete(f"/api/appointments/{booked['id']}")
    assert double_cancel.status_code == 400
    assert double_cancel.get_json()["error"]["code"] == "INVALID_OPERATION"

    # Slot is now free again for rebooking
    rebook = client.post(
        "/api/appointments",
        json={
            "patient_id": sample_patient["id"],
            "doctor_id": sample_doctor["id"],
            "appointment_date": monday,
            "time_slot": "14:00",
            "reason": "Rebooked consultation",
        },
    )
    assert rebook.status_code == 201


def test_appointment_status_tracking_and_invalid_transitions(
    client: FlaskClient,
    sample_patient: dict[str, Any],
    sample_doctor: dict[str, Any],
) -> None:
    monday = next_weekday_iso(0)
    appt_id = client.post(
        "/api/appointments",
        json={
            "patient_id": sample_patient["id"],
            "doctor_id": sample_doctor["id"],
            "appointment_date": monday,
            "time_slot": "09:00",
            "reason": "Blood pressure follow-up",
        },
    ).get_json()["data"]["id"]

    # scheduled -> confirmed
    confirm_res = client.patch(
        f"/api/appointments/{appt_id}/status",
        json={"status": "confirmed"},
    )
    assert confirm_res.status_code == 200
    assert confirm_res.get_json()["data"]["status"] == "confirmed"

    # confirmed -> completed
    complete_res = client.patch(
        f"/api/appointments/{appt_id}/status",
        json={"status": "completed"},
    )
    assert complete_res.status_code == 200
    assert complete_res.get_json()["data"]["status"] == "completed"

    # Cannot transition or cancel a completed appointment
    invalid_transition = client.patch(
        f"/api/appointments/{appt_id}/status",
        json={"status": "scheduled"},
    )
    assert invalid_transition.status_code == 400
    assert invalid_transition.get_json()["error"]["code"] == "INVALID_OPERATION"

    cancel_completed = client.delete(f"/api/appointments/{appt_id}")
    assert cancel_completed.status_code == 400


def test_inactive_patient_and_past_date_rejected(
    client: FlaskClient,
    sample_doctor: dict[str, Any],
) -> None:
    inactive = client.post(
        "/api/patients",
        json={
            "name": "Inactive User",
            "email": "inactive.user@example.com",
            "phone": "+1-555-888-7777",
            "age": 45,
            "gender": "male",
            "is_active": False,
        },
    ).get_json()["data"]

    inactive_res = client.post(
        "/api/appointments",
        json={
            "patient_id": inactive["id"],
            "doctor_id": sample_doctor["id"],
            "appointment_date": next_weekday_iso(0),
            "time_slot": "09:00",
            "reason": "Blocked visit",
        },
    )
    assert inactive_res.status_code == 400
    assert inactive_res.get_json()["error"]["code"] == "INVALID_OPERATION"

    yesterday = (date.today() - timedelta(days=1)).isoformat()
    past_res = client.post(
        "/api/appointments",
        json={
            "patient_id": inactive["id"],
            "doctor_id": sample_doctor["id"],
            "appointment_date": yesterday,
            "time_slot": "09:00",
            "reason": "Past date visit",
        },
    )
    assert past_res.status_code == 400
    assert past_res.get_json()["error"]["code"] == "VALIDATION_ERROR"
