"""Tests for invalid API requests, centralized error handling, config, and web UI."""

from __future__ import annotations

from flask.testing import FlaskClient

from app import create_app


def test_invalid_json_and_missing_fields(client: FlaskClient) -> None:
    malformed = client.post(
        "/api/patients",
        data="{invalid json",
        content_type="application/json",
    )
    assert malformed.status_code == 400
    assert malformed.get_json()["error"]["code"] == "VALIDATION_ERROR"

    non_dict = client.post("/api/appointments", json=["not", "an", "object"])
    assert non_dict.status_code == 400
    assert non_dict.get_json()["error"]["code"] == "VALIDATION_ERROR"

    missing = client.post("/api/appointments", json={"patient_id": "p1"})
    assert missing.status_code == 400
    err = missing.get_json()["error"]
    assert err["code"] == "VALIDATION_ERROR"
    assert "missing_fields" in err["details"]


def test_not_found_and_method_not_allowed_handlers(client: FlaskClient) -> None:
    not_found_route = client.get("/api/nonexistent-endpoint")
    assert not_found_route.status_code == 404
    assert not_found_route.get_json()["error"]["code"] == "NOT_FOUND"

    not_found_entity = client.get("/api/appointments/does-not-exist")
    assert not_found_entity.status_code == 404
    assert not_found_entity.get_json()["error"]["code"] == "NOT_FOUND"

    method_not_allowed = client.delete("/api/health")
    assert method_not_allowed.status_code == 405
    assert method_not_allowed.get_json()["error"]["code"] == "METHOD_NOT_ALLOWED"


def test_health_and_dashboard_ui_render(client: FlaskClient) -> None:
    health_res = client.get("/api/health")
    assert health_res.status_code == 200
    assert health_res.get_json()["data"]["status"] == "healthy"

    ui_res = client.get("/")
    assert ui_res.status_code == 200
    html = ui_res.get_data(as_text=True)
    assert "Book a Medical Appointment" in html
    assert "Doctor Directory" in html
    assert "Patient Registry" in html


def test_seed_demo_data_populates_hospital_records() -> None:
    seeded_app = create_app(
        {
            "TESTING": True,
            "DATABASE_PATH": ":memory:",
            "SEED_DEMO_DATA": True,
            "HOSPITAL_NAME": "Test General Hospital",
        }
    )
    try:
        seeded_client = seeded_app.test_client()
        doctors = seeded_client.get("/api/doctors").get_json()["data"]
        patients = seeded_client.get("/api/patients").get_json()["data"]
        appointments = seeded_client.get("/api/appointments").get_json()["data"]

        assert len(doctors) >= 5
        assert len(patients) >= 3
        assert len(appointments) >= 3
        assert seeded_app.config["HOSPITAL_NAME"] == "Test General Hospital"
    finally:
        seeded_app.extensions["database"].close()
