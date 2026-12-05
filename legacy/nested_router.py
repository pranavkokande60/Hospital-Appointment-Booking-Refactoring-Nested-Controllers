"""Legacy monolithic hospital router demonstrating deeply nested conditional anti-patterns.

WARNING: This module is intentionally preserved for BEFORE/AFTER comparison
only. Do NOT use this router in production. See `app/` for the refactored
modular class-based architecture.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
import re
from typing import Any
from uuid import uuid4

from flask import Flask, jsonify, request


def create_legacy_app() -> Flask:
    """Create a Flask app wired to a single bloated nested-condition hospital router."""
    legacy_app = Flask(__name__)

    # Global mutable in-memory stores coupled directly inside the route closure.
    patients_db: dict[str, dict[str, Any]] = {}
    doctors_db: dict[str, dict[str, Any]] = {}
    appointments_db: dict[str, dict[str, Any]] = {}

    @legacy_app.route(
        "/api/<resource>",
        methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    )
    @legacy_app.route(
        "/api/<resource>/<resource_id>",
        methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    )
    @legacy_app.route(
        "/api/<resource>/<resource_id>/<sub_action>",
        methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    )
    def bloated_nested_router(
        resource: str,
        resource_id: str | None = None,
        sub_action: str | None = None,
    ):
        """Monolithic route handler mixing HTTP dispatch, validation, and DB logic."""
        method = request.method
        now = datetime.now(timezone.utc).isoformat()

        if resource == "patients":
            if sub_action is not None:
                return jsonify({
                    "success": False,
                    "error": {"code": "NOT_FOUND", "message": "Unknown patient endpoint."},
                }), 404
            else:
                if resource_id is None:
                    if method == "GET":
                        return jsonify({
                            "success": True,
                            "message": "Patients retrieved successfully.",
                            "data": list(patients_db.values()),
                        }), 200
                    elif method == "POST":
                        data = request.get_json(silent=True)
                        if data is None or not isinstance(data, dict):
                            return jsonify({
                                "success": False,
                                "error": {
                                    "code": "VALIDATION_ERROR",
                                    "message": "Request body must be a valid JSON object.",
                                },
                            }), 400
                        else:
                            if not isinstance(data.get("name"), str) or not data["name"].strip():
                                return jsonify({
                                    "success": False,
                                    "error": {
                                        "code": "VALIDATION_ERROR",
                                        "message": "Field 'name' must be a non-empty string.",
                                    },
                                }), 400
                            else:
                                if not isinstance(data.get("email"), str) or not data["email"].strip():
                                    return jsonify({
                                        "success": False,
                                        "error": {
                                            "code": "VALIDATION_ERROR",
                                            "message": "Field 'email' must be a non-empty string.",
                                        },
                                    }), 400
                                else:
                                    # Duplicated email regex #1
                                    email = data["email"].strip().lower()
                                    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
                                        return jsonify({
                                            "success": False,
                                            "error": {
                                                "code": "VALIDATION_ERROR",
                                                "message": "Invalid email format.",
                                            },
                                        }), 400
                                    else:
                                        if any(p["email"] == email for p in patients_db.values()):
                                            return jsonify({
                                                "success": False,
                                                "error": {
                                                    "code": "CONFLICT_ERROR",
                                                    "message": f"Patient with email '{email}' is already registered.",
                                                },
                                            }), 409
                                        else:
                                            phone = data.get("phone")
                                            age = data.get("age")
                                            gender = data.get("gender")
                                            if not isinstance(phone, str) or len(re.sub(r"\D", "", phone)) < 7:
                                                return jsonify({
                                                    "success": False,
                                                    "error": {
                                                        "code": "VALIDATION_ERROR",
                                                        "message": "Invalid phone number format.",
                                                    },
                                                }), 400
                                            elif isinstance(age, bool) or not isinstance(age, int) or age < 0 or age > 120:
                                                return jsonify({
                                                    "success": False,
                                                    "error": {
                                                        "code": "VALIDATION_ERROR",
                                                        "message": "Patient age must be between 0 and 120.",
                                                    },
                                                }), 400
                                            elif not isinstance(gender, str) or gender.strip().lower() not in {"male", "female", "other"}:
                                                return jsonify({
                                                    "success": False,
                                                    "error": {
                                                        "code": "VALIDATION_ERROR",
                                                        "message": "Invalid gender.",
                                                    },
                                                }), 400
                                            else:
                                                pid = str(uuid4())
                                                record = {
                                                    "id": pid,
                                                    "name": data["name"].strip(),
                                                    "email": email,
                                                    "phone": phone.strip(),
                                                    "age": age,
                                                    "gender": gender.strip().lower(),
                                                    "blood_group": data.get("blood_group"),
                                                    "medical_notes": data.get("medical_notes"),
                                                    "is_active": bool(data.get("is_active", True)),
                                                    "created_at": now,
                                                    "updated_at": now,
                                                }
                                                patients_db[pid] = record
                                                return jsonify({
                                                    "success": True,
                                                    "message": "Patient registered successfully.",
                                                    "data": record,
                                                }), 201
                    else:
                        return jsonify({
                            "success": False,
                            "error": {
                                "code": "METHOD_NOT_ALLOWED",
                                "message": f"Method {method} is not allowed for /api/patients.",
                            },
                        }), 405
                else:
                    if resource_id not in patients_db:
                        return jsonify({
                            "success": False,
                            "error": {
                                "code": "NOT_FOUND",
                                "message": f"Patient '{resource_id}' not found.",
                            },
                        }), 404
                    elif method == "GET":
                        return jsonify({
                            "success": True,
                            "message": "Patient retrieved successfully.",
                            "data": patients_db[resource_id],
                        }), 200
                    elif method == "DELETE":
                        deleted = patients_db.pop(resource_id)
                        return jsonify({
                            "success": True,
                            "message": "Patient deleted successfully.",
                            "data": deleted,
                        }), 200
                    else:
                        return jsonify({
                            "success": False,
                            "error": {
                                "code": "METHOD_NOT_ALLOWED",
                                "message": f"Method {method} not allowed.",
                            },
                        }), 405

        elif resource == "doctors":
            if resource_id is None:
                if sub_action is not None:
                    return jsonify({
                        "success": False,
                        "error": {"code": "NOT_FOUND", "message": "Unknown doctor endpoint."},
                    }), 404
                else:
                    if method == "GET":
                        spec = request.args.get("specialization")
                        docs = list(doctors_db.values())
                        if spec:
                            docs = [d for d in docs if d["specialization"].lower() == spec.strip().lower()]
                        return jsonify({
                            "success": True,
                            "message": "Doctors retrieved successfully.",
                            "data": docs,
                        }), 200
                    elif method == "POST":
                        data = request.get_json(silent=True)
                        if not isinstance(data, dict):
                            return jsonify({
                                "success": False,
                                "error": {"code": "VALIDATION_ERROR", "message": "Invalid JSON."},
                            }), 400
                        else:
                            if not isinstance(data.get("name"), str) or not data["name"].strip():
                                return jsonify({
                                    "success": False,
                                    "error": {"code": "VALIDATION_ERROR", "message": "Field 'name' is required."},
                                }), 400
                            elif not isinstance(data.get("email"), str) or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", data["email"].strip().lower()):
                                # Duplicated email regex #2
                                return jsonify({
                                    "success": False,
                                    "error": {"code": "VALIDATION_ERROR", "message": "Invalid email format."},
                                }), 400
                            elif not isinstance(data.get("specialization"), str) or not data["specialization"].strip():
                                return jsonify({
                                    "success": False,
                                    "error": {"code": "VALIDATION_ERROR", "message": "Field 'specialization' is required."},
                                }), 400
                            else:
                                did = str(uuid4())
                                doc_record = {
                                    "id": did,
                                    "name": data["name"].strip(),
                                    "email": data["email"].strip().lower(),
                                    "phone": str(data.get("phone", "+1-555-000-0000")),
                                    "specialization": data["specialization"].strip(),
                                    "department": str(data.get("department", "General")),
                                    "experience_years": int(data.get("experience_years", 1)),
                                    "consultation_fee": float(data.get("consultation_fee", 100.0)),
                                    "available_days": data.get("available_days", ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]),
                                    "available_slots": data.get("available_slots", ["09:00", "10:00", "11:00", "14:00"]),
                                    "is_available": bool(data.get("is_available", True)),
                                    "created_at": now,
                                    "updated_at": now,
                                }
                                doctors_db[did] = doc_record
                                return jsonify({
                                    "success": True,
                                    "message": "Doctor registered successfully.",
                                    "data": doc_record,
                                }), 201
                    else:
                        return jsonify({
                            "success": False,
                            "error": {"code": "METHOD_NOT_ALLOWED", "message": f"Method {method} not allowed."},
                        }), 405
            else:
                if resource_id not in doctors_db:
                    return jsonify({
                        "success": False,
                        "error": {"code": "NOT_FOUND", "message": f"Doctor '{resource_id}' not found."},
                    }), 404
                elif sub_action == "availability" and method == "PATCH":
                    data = request.get_json(silent=True) or {}
                    if "is_available" in data and isinstance(data["is_available"], bool):
                        doctors_db[resource_id]["is_available"] = data["is_available"]
                        doctors_db[resource_id]["updated_at"] = now
                        return jsonify({
                            "success": True,
                            "message": "Doctor availability updated successfully.",
                            "data": doctors_db[resource_id],
                        }), 200
                    return jsonify({
                        "success": False,
                        "error": {"code": "VALIDATION_ERROR", "message": "Invalid availability payload."},
                    }), 400
                elif sub_action is None and method == "GET":
                    return jsonify({
                        "success": True,
                        "message": "Doctor retrieved successfully.",
                        "data": doctors_db[resource_id],
                    }), 200
                else:
                    return jsonify({
                        "success": False,
                        "error": {"code": "NOT_FOUND", "message": "Unknown doctor endpoint."},
                    }), 404

        elif resource == "appointments":
            if resource_id is None:
                if sub_action is not None:
                    return jsonify({
                        "success": False,
                        "error": {"code": "NOT_FOUND", "message": "Unknown appointment endpoint."},
                    }), 404
                elif method == "GET":
                    return jsonify({
                        "success": True,
                        "message": "Appointments retrieved successfully.",
                        "data": list(appointments_db.values()),
                    }), 200
                elif method == "POST":
                    data = request.get_json(silent=True)
                    if not isinstance(data, dict):
                        return jsonify({
                            "success": False,
                            "error": {"code": "VALIDATION_ERROR", "message": "Invalid JSON object."},
                        }), 400
                    else:
                        pid = data.get("patient_id")
                        did = data.get("doctor_id")
                        appt_date = data.get("appointment_date")
                        slot = data.get("time_slot")
                        reason = data.get("reason")
                        if not isinstance(pid, str) or pid not in patients_db:
                            return jsonify({
                                "success": False,
                                "error": {"code": "NOT_FOUND", "message": f"Patient '{pid}' not found."},
                            }), 404
                        else:
                            if not patients_db[pid]["is_active"]:
                                return jsonify({
                                    "success": False,
                                    "error": {"code": "INVALID_OPERATION", "message": "Inactive patients cannot book appointments."},
                                }), 400
                            else:
                                if not isinstance(did, str) or did not in doctors_db:
                                    return jsonify({
                                        "success": False,
                                        "error": {"code": "NOT_FOUND", "message": f"Doctor '{did}' not found."},
                                    }), 404
                                else:
                                    doc = doctors_db[did]
                                    if not doc["is_available"]:
                                        return jsonify({
                                            "success": False,
                                            "error": {
                                                "code": "INVALID_OPERATION",
                                                "message": f"{doc['name']} is currently unavailable for appointments.",
                                            },
                                        }), 400
                                    else:
                                        try:
                                            parsed_date = date.fromisoformat(str(appt_date))
                                        except ValueError:
                                            return jsonify({
                                                "success": False,
                                                "error": {"code": "VALIDATION_ERROR", "message": "Invalid date."},
                                            }), 400
                                        if parsed_date < date.today():
                                            return jsonify({
                                                "success": False,
                                                "error": {"code": "VALIDATION_ERROR", "message": "Appointment date cannot be in the past."},
                                            }), 400
                                        if slot not in doc["available_slots"]:
                                            return jsonify({
                                                "success": False,
                                                "error": {"code": "INVALID_OPERATION", "message": "Invalid slot."},
                                            }), 400
                                        for existing in appointments_db.values():
                                            if existing["status"] in ("scheduled", "confirmed") and existing["appointment_date"] == parsed_date.isoformat() and existing["time_slot"] == slot:
                                                if existing["doctor_id"] == did:
                                                    return jsonify({
                                                        "success": False,
                                                        "error": {"code": "CONFLICT_ERROR", "message": "Duplicate or conflicting doctor slot."},
                                                    }), 409
                                                if existing["patient_id"] == pid:
                                                    return jsonify({
                                                        "success": False,
                                                        "error": {"code": "CONFLICT_ERROR", "message": "Patient already booked at this slot."},
                                                    }), 409
                                        if not isinstance(reason, str) or len(reason.strip()) < 3:
                                            return jsonify({
                                                "success": False,
                                                "error": {"code": "VALIDATION_ERROR", "message": "Field 'reason' is required."},
                                            }), 400
                                        aid = str(uuid4())
                                        appt_record = {
                                            "id": aid,
                                            "patient_id": pid,
                                            "doctor_id": did,
                                            "appointment_date": parsed_date.isoformat(),
                                            "time_slot": slot,
                                            "reason": reason.strip(),
                                            "notes": data.get("notes"),
                                            "cancellation_reason": None,
                                            "status": "scheduled",
                                            "created_at": now,
                                            "updated_at": now,
                                        }
                                        appointments_db[aid] = appt_record
                                        return jsonify({
                                            "success": True,
                                            "message": "Appointment booked successfully.",
                                            "data": appt_record,
                                        }), 201
                else:
                    return jsonify({
                        "success": False,
                        "error": {"code": "METHOD_NOT_ALLOWED", "message": f"Method {method} not allowed."},
                    }), 405
            else:
                if resource_id not in appointments_db:
                    return jsonify({
                        "success": False,
                        "error": {"code": "NOT_FOUND", "message": f"Appointment '{resource_id}' not found."},
                    }), 404
                elif sub_action is None and method == "DELETE":
                    appt = appointments_db[resource_id]
                    if appt["status"] not in ("scheduled", "confirmed"):
                        return jsonify({
                            "success": False,
                            "error": {
                                "code": "INVALID_OPERATION",
                                "message": f"Cannot cancel appointment with status '{appt['status']}'.",
                            },
                        }), 400
                    appt["status"] = "cancelled"
                    appt["updated_at"] = now
                    return jsonify({
                        "success": True,
                        "message": "Appointment cancelled successfully.",
                        "data": appt,
                    }), 200
                elif sub_action == "status" and method == "PATCH":
                    data = request.get_json(silent=True) or {}
                    new_status = data.get("status")
                    appt = appointments_db[resource_id]
                    transitions = {
                        "scheduled": {"confirmed", "completed", "cancelled", "no_show"},
                        "confirmed": {"completed", "cancelled", "no_show"},
                        "completed": set(),
                        "cancelled": set(),
                        "no_show": set(),
                    }
                    if new_status not in transitions or new_status not in transitions[appt["status"]]:
                        return jsonify({
                            "success": False,
                            "error": {"code": "INVALID_OPERATION", "message": "Invalid status transition."},
                        }), 400
                    appt["status"] = new_status
                    appt["updated_at"] = now
                    return jsonify({
                        "success": True,
                        "message": "Appointment status updated successfully.",
                        "data": appt,
                    }), 200
                else:
                    return jsonify({
                        "success": False,
                        "error": {"code": "NOT_FOUND", "message": "Unknown appointment endpoint."},
                    }), 404

        return jsonify({
            "success": False,
            "error": {"code": "NOT_FOUND", "message": f"Unknown resource '{resource}'."},
        }), 404

    return legacy_app
