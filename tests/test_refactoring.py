"""Architectural tests verifying controller delegation, error isolation, and legacy parity."""

from __future__ import annotations

import inspect
from unittest.mock import MagicMock

from flask.testing import FlaskClient

from app import create_app
from app.models.appointment import Appointment
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.routes import router as router_module
from tests.conftest import next_weekday_iso


def test_controllers_delegate_to_injected_services() -> None:
    mock_patient_service = MagicMock()
    mock_doctor_service = MagicMock()
    mock_appointment_service = MagicMock()

    mock_patient_service.register_patient.return_value = Patient(
        id="pat-mock-1",
        name="Mock Patient",
        email="mock@example.com",
        phone="+1-555-100-2000",
        age=30,
        gender="female",
    )
    mock_doctor_service.list_doctors.return_value = [
        Doctor(
            id="doc-mock-1",
            name="Dr. Mock",
            email="dr.mock@hospital.org",
            phone="+1-555-200-3000",
            specialization="Cardiology",
            department="Heart Care",
        )
    ]
    mock_appointment_service.book_appointment.return_value = Appointment(
        id="apt-mock-1",
        patient_id="pat-mock-1",
        doctor_id="doc-mock-1",
        appointment_date=next_weekday_iso(0),
        time_slot="09:00",
        reason="Routine exam",
        status="scheduled",
    )

    test_app = create_app(
        config={"TESTING": True, "DATABASE_PATH": ":memory:", "SEED_DEMO_DATA": False},
        patient_service=mock_patient_service,
        doctor_service=mock_doctor_service,
        appointment_service=mock_appointment_service,
    )
    try:
        test_client = test_app.test_client()

        pat_res = test_client.post(
            "/api/patients",
            json={
                "name": "Mock Patient",
                "email": "mock@example.com",
                "phone": "+1-555-100-2000",
                "age": 30,
                "gender": "female",
            },
        )
        assert pat_res.status_code == 201
        mock_patient_service.register_patient.assert_called_once()

        doc_res = test_client.get("/api/doctors?specialization=Cardiology")
        assert doc_res.status_code == 200
        mock_doctor_service.list_doctors.assert_called_once_with(
            specialization="Cardiology",
            available=None,
            search=None,
        )

        apt_res = test_client.post(
            "/api/appointments",
            json={
                "patient_id": "pat-mock-1",
                "doctor_id": "doc-mock-1",
                "appointment_date": next_weekday_iso(0),
                "time_slot": "09:00",
                "reason": "Routine exam",
            },
        )
        assert apt_res.status_code == 201
        mock_appointment_service.book_appointment.assert_called_once()
    finally:
        test_app.extensions["database"].close()


def test_unexpected_service_exception_sanitized_to_500() -> None:
    mock_appointment_service = MagicMock()
    mock_appointment_service.list_appointments.side_effect = RuntimeError(
        "sensitive internal connection string"
    )

    test_app = create_app(
        config={"TESTING": True, "DATABASE_PATH": ":memory:", "SEED_DEMO_DATA": False},
        appointment_service=mock_appointment_service,
    )
    try:
        res = test_app.test_client().get("/api/appointments")
        assert res.status_code == 500
        body = res.get_json()
        assert body["success"] is False
        assert body["error"]["code"] == "INTERNAL_SERVER_ERROR"
        assert "sensitive internal connection string" not in body["error"]["message"]
    finally:
        test_app.extensions["database"].close()


def test_router_contains_no_nested_conditional_branches() -> None:
    source = inspect.getsource(router_module)
    assert "if " not in source
    assert "elif " not in source
    assert "else:" not in source


def test_behavioral_parity_between_legacy_and_refactored(
    client: FlaskClient,
    legacy_client: FlaskClient,
) -> None:
    monday = next_weekday_iso(0)
    patient_payload = {
        "name": "Parity Patient",
        "email": "parity.patient@example.com",
        "phone": "+1-555-901-1111",
        "age": 35,
        "gender": "female",
    }
    doctor_payload = {
        "name": "Dr. Parity",
        "email": "parity.doc@hospital.org",
        "phone": "+1-555-901-2222",
        "specialization": "General Medicine",
        "available_days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
        "available_slots": ["09:00", "10:00"],
        "is_available": True,
    }

    for active_client in (legacy_client, client):
        p_res = active_client.post("/api/patients", json=patient_payload)
        d_res = active_client.post("/api/doctors", json=doctor_payload)
        assert p_res.status_code == 201
        assert d_res.status_code == 201

        pid = p_res.get_json()["data"]["id"]
        did = d_res.get_json()["data"]["id"]

        book_res = active_client.post(
            "/api/appointments",
            json={
                "patient_id": pid,
                "doctor_id": did,
                "appointment_date": monday,
                "time_slot": "09:00",
                "reason": "Annual physical",
            },
        )
        assert book_res.status_code == 201
        aid = book_res.get_json()["data"]["id"]

        dup_res = active_client.post(
            "/api/appointments",
            json={
                "patient_id": pid,
                "doctor_id": did,
                "appointment_date": monday,
                "time_slot": "09:00",
                "reason": "Duplicate physical",
            },
        )
        assert dup_res.status_code == 409

        cancel_res = active_client.delete(f"/api/appointments/{aid}")
        assert cancel_res.status_code == 200
        assert cancel_res.get_json()["data"]["status"] == "cancelled"
