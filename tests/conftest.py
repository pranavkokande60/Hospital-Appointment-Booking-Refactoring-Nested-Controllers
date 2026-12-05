"""Shared Pytest fixtures for the Hospital Appointment Booking System test suite."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import date, timedelta
from typing import Any

import pytest
from flask import Flask
from flask.testing import FlaskClient

from app import create_app
from legacy.nested_router import create_legacy_app


def next_weekday_iso(target_weekday: int = 0) -> str:
    """Return the next upcoming ISO date matching `target_weekday` (0=Monday)."""
    candidate = date.today() + timedelta(days=1)
    while candidate.weekday() != target_weekday:
        candidate += timedelta(days=1)
    return candidate.isoformat()


@pytest.fixture
def app() -> Iterator[Flask]:
    """Create a fresh refactored Flask application with an isolated in-memory DB."""
    application = create_app(
        {
            "TESTING": True,
            "DATABASE_PATH": ":memory:",
            "SEED_DEMO_DATA": False,
        }
    )
    yield application
    db = application.extensions.get("database")
    if db is not None:
        db.close()


@pytest.fixture
def client(app: Flask) -> FlaskClient:
    """Create a Flask test client for the refactored application."""
    return app.test_client()


@pytest.fixture
def legacy_app() -> Flask:
    """Create a fresh legacy nested-router Flask application."""
    application = create_legacy_app()
    application.config["TESTING"] = True
    return application


@pytest.fixture
def legacy_client(legacy_app: Flask) -> FlaskClient:
    """Create a Flask test client for the legacy nested router."""
    return legacy_app.test_client()


@pytest.fixture
def sample_patient(client: FlaskClient) -> dict[str, Any]:
    """Register and return an active sample patient."""
    response = client.post(
        "/api/patients",
        json={
            "name": "Alice Johnson",
            "email": "alice.johnson@example.com",
            "phone": "+1-555-310-1001",
            "age": 31,
            "gender": "female",
            "blood_group": "O+",
            "medical_notes": "No known drug allergies",
        },
    )
    assert response.status_code == 201
    return response.get_json()["data"]


@pytest.fixture
def sample_doctor(client: FlaskClient) -> dict[str, Any]:
    """Register and return an available sample doctor working Mon-Fri."""
    response = client.post(
        "/api/doctors",
        json={
            "name": "Dr. Elena Vance",
            "email": "elena.vance@hospital.org",
            "phone": "+1-555-201-5001",
            "specialization": "Cardiology",
            "department": "Heart Center",
            "experience_years": 12,
            "consultation_fee": 175.0,
            "available_days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
            "available_slots": ["09:00", "10:00", "11:00", "14:00"],
            "is_available": True,
        },
    )
    assert response.status_code == 201
    return response.get_json()["data"]


@pytest.fixture
def unavailable_doctor(client: FlaskClient) -> dict[str, Any]:
    """Register and return a doctor who is currently unavailable."""
    response = client.post(
        "/api/doctors",
        json={
            "name": "Dr. Marcus Grey",
            "email": "marcus.grey@hospital.org",
            "phone": "+1-555-201-5002",
            "specialization": "Neurology",
            "department": "Neuroscience Wing",
            "experience_years": 9,
            "consultation_fee": 190.0,
            "available_days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
            "available_slots": ["09:00", "10:00", "14:00"],
            "is_available": False,
        },
    )
    assert response.status_code == 201
    return response.get_json()["data"]
