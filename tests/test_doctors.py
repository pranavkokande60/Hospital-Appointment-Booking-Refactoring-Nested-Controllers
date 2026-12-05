"""Unit and integration tests for Doctor listing, specialization, and availability."""

from __future__ import annotations

from typing import Any

from flask.testing import FlaskClient

from tests.conftest import next_weekday_iso


def test_register_list_and_filter_doctors(
    client: FlaskClient,
    sample_doctor: dict[str, Any],
    unavailable_doctor: dict[str, Any],
) -> None:
    all_res = client.get("/api/doctors")
    assert all_res.status_code == 200
    assert len(all_res.get_json()["data"]) == 2

    cardio_res = client.get("/api/doctors?specialization=cardiology")
    assert cardio_res.status_code == 200
    cardio_docs = cardio_res.get_json()["data"]
    assert len(cardio_docs) == 1
    assert cardio_docs[0]["id"] == sample_doctor["id"]

    avail_res = client.get("/api/doctors?available=true")
    assert avail_res.status_code == 200
    assert len(avail_res.get_json()["data"]) == 1

    specs_res = client.get("/api/doctors/specializations")
    assert specs_res.status_code == 200
    assert specs_res.get_json()["data"] == ["Cardiology", "Neurology"]


def test_update_doctor_availability_and_schedule(
    client: FlaskClient, sample_doctor: dict[str, Any]
) -> None:
    patch_res = client.patch(
        f"/api/doctors/{sample_doctor['id']}/availability",
        json={
            "is_available": False,
            "available_days": ["Monday", "Wednesday"],
            "available_slots": ["10:00", "15:30"],
        },
    )
    assert patch_res.status_code == 200
    updated = patch_res.get_json()["data"]
    assert updated["is_available"] is False
    assert updated["available_days"] == ["Monday", "Wednesday"]
    assert updated["available_slots"] == ["10:00", "15:30"]


def test_invalid_doctor_availability_updates(
    client: FlaskClient, sample_doctor: dict[str, Any]
) -> None:
    no_fields = client.patch(
        f"/api/doctors/{sample_doctor['id']}/availability",
        json={"department": "Ignored"},
    )
    assert no_fields.status_code == 400

    bad_day = client.patch(
        f"/api/doctors/{sample_doctor['id']}/availability",
        json={"available_days": ["Funday"]},
    )
    assert bad_day.status_code == 400

    bad_slot = client.patch(
        f"/api/doctors/{sample_doctor['id']}/availability",
        json={"available_slots": ["25:99"]},
    )
    assert bad_slot.status_code == 400


def test_doctor_slots_reflects_booked_and_available_slots(
    client: FlaskClient,
    sample_patient: dict[str, Any],
    sample_doctor: dict[str, Any],
) -> None:
    monday = next_weekday_iso(0)
    sunday = next_weekday_iso(6)

    book_res = client.post(
        "/api/appointments",
        json={
            "patient_id": sample_patient["id"],
            "doctor_id": sample_doctor["id"],
            "appointment_date": monday,
            "time_slot": "09:00",
            "reason": "Annual cardiac check",
        },
    )
    assert book_res.status_code == 201

    monday_slots = client.get(f"/api/doctors/{sample_doctor['id']}/slots?date={monday}")
    assert monday_slots.status_code == 200
    data = monday_slots.get_json()["data"]
    assert data["works_on_day"] is True
    assert data["booked_slots"] == ["09:00"]
    assert "09:00" not in data["available_slots"]
    assert "10:00" in data["available_slots"]

    sunday_slots = client.get(f"/api/doctors/{sample_doctor['id']}/slots?date={sunday}")
    assert sunday_slots.status_code == 200
    assert sunday_slots.get_json()["data"]["works_on_day"] is False
    assert sunday_slots.get_json()["data"]["available_slots"] == []


def test_duplicate_doctor_email_and_not_found(
    client: FlaskClient, sample_doctor: dict[str, Any]
) -> None:
    dup_res = client.post(
        "/api/doctors",
        json={
            "name": "Dr. Duplicate",
            "email": sample_doctor["email"],
            "phone": "+1-555-201-9999",
            "specialization": "Cardiology",
        },
    )
    assert dup_res.status_code == 409

    missing_res = client.get("/api/doctors/nonexistent-doctor")
    assert missing_res.status_code == 404
