"""Unit and integration tests for Patient registration, validation, and management."""

from __future__ import annotations

from typing import Any

import pytest
from flask.testing import FlaskClient

from tests.conftest import next_weekday_iso


def test_register_and_get_patient(client: FlaskClient) -> None:
    response = client.post(
        "/api/patients",
        json={
            "name": "  Rohan Kulkarni  ",
            "email": "ROHAN@Example.com",
            "phone": "+1-555-400-8899",
            "age": 28,
            "gender": "Male",
            "blood_group": "ab+",
            "medical_notes": "Annual checkup",
        },
    )
    assert response.status_code == 201
    body = response.get_json()
    assert body["success"] is True
    patient = body["data"]
    assert patient["name"] == "Rohan Kulkarni"
    assert patient["email"] == "rohan@example.com"
    assert patient["gender"] == "male"
    assert patient["blood_group"] == "AB+"
    assert patient["is_active"] is True

    get_res = client.get(f"/api/patients/{patient['id']}")
    assert get_res.status_code == 200
    assert get_res.get_json()["data"]["id"] == patient["id"]


def test_list_search_and_filter_patients(
    client: FlaskClient, sample_patient: dict[str, Any]
) -> None:
    inactive_res = client.post(
        "/api/patients",
        json={
            "name": "Inactive Patient",
            "email": "inactive@example.com",
            "phone": "+1-555-310-9999",
            "age": 52,
            "gender": "other",
            "is_active": False,
        },
    )
    assert inactive_res.status_code == 201

    all_res = client.get("/api/patients")
    assert all_res.status_code == 200
    assert len(all_res.get_json()["data"]) == 2

    active_res = client.get("/api/patients?active=true")
    assert active_res.status_code == 200
    assert len(active_res.get_json()["data"]) == 1
    assert active_res.get_json()["data"][0]["id"] == sample_patient["id"]

    search_res = client.get("/api/patients?search=alice")
    assert search_res.status_code == 200
    assert len(search_res.get_json()["data"]) == 1


@pytest.mark.parametrize(
    "bad_payload",
    [
        {"email": "a@b.com", "phone": "1234567", "age": 25, "gender": "male"},
        {"name": "A", "email": "a@b.com", "phone": "1234567", "age": 25, "gender": "male"},
        {"name": "Valid Name", "email": "not-an-email", "phone": "1234567", "age": 25, "gender": "male"},
        {"name": "Valid Name", "email": "a@b.com", "phone": "123", "age": 25, "gender": "male"},
        {"name": "Valid Name", "email": "a@b.com", "phone": "1234567", "age": -1, "gender": "male"},
        {"name": "Valid Name", "email": "a@b.com", "phone": "1234567", "age": 125, "gender": "male"},
        {"name": "Valid Name", "email": "a@b.com", "phone": "1234567", "age": True, "gender": "male"},
        {"name": "Valid Name", "email": "a@b.com", "phone": "1234567", "age": 25, "gender": "unknown"},
        {
            "name": "Valid Name",
            "email": "a@b.com",
            "phone": "1234567",
            "age": 25,
            "gender": "female",
            "blood_group": "XYZ",
        },
    ],
)
def test_invalid_patient_information_rejected(
    client: FlaskClient, bad_payload: dict[str, Any]
) -> None:
    response = client.post("/api/patients", json=bad_payload)
    assert response.status_code == 400
    body = response.get_json()
    assert body["success"] is False
    assert body["error"]["code"] == "VALIDATION_ERROR"


def test_duplicate_patient_email_rejected(
    client: FlaskClient, sample_patient: dict[str, Any]
) -> None:
    response = client.post(
        "/api/patients",
        json={
            "name": "Another Alice",
            "email": sample_patient["email"].upper(),
            "phone": "+1-555-777-8888",
            "age": 30,
            "gender": "female",
        },
    )
    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "CONFLICT_ERROR"


def test_update_and_delete_patient(
    client: FlaskClient, sample_patient: dict[str, Any]
) -> None:
    update_res = client.put(
        f"/api/patients/{sample_patient['id']}",
        json={"age": 32, "medical_notes": "Updated allergy note", "is_active": False},
    )
    assert update_res.status_code == 200
    updated = update_res.get_json()["data"]
    assert updated["age"] == 32
    assert updated["medical_notes"] == "Updated allergy note"
    assert updated["is_active"] is False

    delete_res = client.delete(f"/api/patients/{sample_patient['id']}")
    assert delete_res.status_code == 200

    missing_res = client.get(f"/api/patients/{sample_patient['id']}")
    assert missing_res.status_code == 404


def test_cannot_delete_patient_with_active_appointment(
    client: FlaskClient,
    sample_patient: dict[str, Any],
    sample_doctor: dict[str, Any],
) -> None:
    book_res = client.post(
        "/api/appointments",
        json={
            "patient_id": sample_patient["id"],
            "doctor_id": sample_doctor["id"],
            "appointment_date": next_weekday_iso(0),
            "time_slot": "09:00",
            "reason": "Chest pain evaluation",
        },
    )
    assert book_res.status_code == 201

    delete_res = client.delete(f"/api/patients/{sample_patient['id']}")
    assert delete_res.status_code == 400
    assert delete_res.get_json()["error"]["code"] == "INVALID_OPERATION"


def test_update_patient_empty_body_and_invalid_query_filter(
    client: FlaskClient, sample_patient: dict[str, Any]
) -> None:
    empty_put = client.put(f"/api/patients/{sample_patient['id']}", json={})
    assert empty_put.status_code == 400

    bad_filter = client.get("/api/patients?active=maybe")
    assert bad_filter.status_code == 400
