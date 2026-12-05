# Hospital Appointment Booking System – Refactoring Nested Controllers

A complete, production-ready **Hospital Appointment Booking System** built with Python, Flask, SQLite, and a responsive medical dashboard UI—demonstrating how to refactor a bloated nested-condition backend router into a clean, modular, class-based architecture.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Core Features](#core-features)
- [Architecture Overview](#architecture-overview)
- [Project Structure](#project-structure)
- [Quick Start (One-Command Run)](#quick-start-one-command-run)
- [Environment Configuration](#environment-configuration)
- [API Reference](#api-reference)
- [Testing & CI Automation](#testing--ci-automation)
- [Documentation](#documentation)
- [License](#license)

---

## Project Overview

This project showcases a real-world backend refactoring in the healthcare domain:

1. **Before Refactoring (`legacy/nested_router.py`)**: A monolithic route handler (`bloated_nested_router`) that mixes URL dispatching, payload validation, duplicate/conflict checks, status transitions, and storage mutations inside deeply nested `if / elif / else` branches.
2. **After Refactoring (`app/`)**: A layered, object-oriented Flask application with flat REST routes, class-based controllers (`BaseController`, `PatientController`, `DoctorController`, `AppointmentController`), dedicated domain services (`PatientService`, `DoctorService`, `AppointmentService`), typed models, and SQLite repositories behind `Protocol` interfaces—paired with a responsive clinical web dashboard.

---

## Core Features

### Backend & Domain Logic
- **Patient Registration & Management**: Register, search, filter, update, and safely delete patients with email uniqueness and active-status enforcement.
- **Doctor Directory & Specialization**: Manage physicians, filter by specialization or availability, and list active hospital specializations.
- **Doctor Availability Management**: Toggle doctor availability, configure working days and consultation time slots, and query real-time available vs. booked slots per date.
- **Appointment Booking & Conflict Prevention**:
  - Prevents **duplicate bookings** (same patient, doctor, date, and slot).
  - Prevents **doctor double-bookings** (different patients booking the same doctor slot).
  - Prevents **patient overlapping bookings** (same patient booking two doctors at the same time).
  - Rejects unavailable doctors, off-days, unscheduled time slots, inactive patients, and past dates.
- **Appointment Status Tracking & Cancellation**: Explicit state machine (`scheduled` → `confirmed` → `completed` / `cancelled` / `no_show`), with cancellation freeing the slot for future bookings.
- **Centralized Error Handling & Validation**: Standardized JSON success/error envelopes (`400`, `404`, `405`, `409`, `500`) without leaking internal tracebacks.

### Frontend Medical Dashboard
- Responsive medical-themed UI served directly from Flask (`/`):
  - **Overview**: Real-time KPI cards, upcoming appointments triage, and doctors on duty.
  - **Book Appointment**: Patient picker, specialization filter, live date/slot availability grid, and inline validation feedback.
  - **Appointments**: Filter by status, doctor, or date; confirm, complete, mark no-show, or cancel in one click.
  - **Doctor Directory**: Search/filter specialists, toggle availability live, and add new doctors.
  - **Patient Dashboard**: Register, search, edit, and manage patient profiles.

---

## Architecture Overview

The application implements a **5-layer dependency-injected Flask architecture** assembled inside `create_app()` (`app/__init__.py`):

- **Routes (`app/routes/`)**: Flat `Blueprint.add_url_rule()` mappings (`router.py`) with zero nested conditionals, plus the dashboard UI route (`web.py`).
- **Controllers (`app/controllers/`)**: Class-based HTTP adapters (`PatientController`, `DoctorController`, `AppointmentController`) inheriting from `BaseController` (`get_json_body`, `require_fields`, `handle_action`). They translate HTTP transport to domain service calls without embedding business rules or SQL.
- **Services (`app/services/`)**: Pure domain logic (`PatientService`, `DoctorService`, `AppointmentService`) using guard clauses, early `AppError` exceptions, 3-way booking conflict prevention, per-date slot computation, and the `AppointmentStatus` state machine.
- **Models (`app/models/`)**: Typed `@dataclass` entities (`Patient`, `Doctor`, `Appointment`) and `StrEnum` definitions (`Gender`, `AppointmentStatus`).
- **Repositories & Database (`app/repositories/`, `app/database/`)**: Structural `Protocol` contracts (`PatientRepository`, `DoctorRepository`, `AppointmentRepository`) implemented by parameterized SQLite repositories (`SQLitePatientRepository`, `SQLiteDoctorRepository`, `SQLiteAppointmentRepository`) backed by `DatabaseManager` (`PRAGMA foreign_keys = ON`, transactional `session()`).
- **Configuration & Error Boundary (`app/config.py`, `app/utils/`)**: Immutable `AppConfig` loaded via `.env`, pure `validators.py`, and centralized JSON error handling (`ValidationError`, `NotFoundError`, `ConflictError`, `InvalidOperationError`).

> **Note on `Admin` Role:** The current codebase does not persist an `Admin` model or `admins` table. Administrative operations (doctor registration, availability updates, patient management, status transitions, and `/api/dashboard/summary` KPIs) are exposed through the clinical dashboard and REST controllers; `Admin` is modeled in the UML Class Diagram as a `<<conceptual role>>` interacting with those controller boundaries.

### UML & Architecture Diagrams (`docs/diagrams/`)

All diagrams match the existing codebase and SQLite `SCHEMA_SQL` and are maintained in both **Mermaid** (`.mmd`, rendered directly on GitHub) and **PlantUML** (`.puml`) formats:

| Diagram | Scope | Mermaid | PlantUML |
| :--- | :--- | :--- | :--- |
| **UML Class Diagram** | `Patient`, `Doctor`, `Appointment`, conceptual `Admin`, controllers, services, repository protocols, SQLite repos, `DatabaseManager`, and `AppError` hierarchy | [class-diagram.mmd](docs/diagrams/class-diagram.mmd) | [class-diagram.puml](docs/diagrams/plantuml/class-diagram.puml) |
| **ER Diagram** | `patients`, `doctors`, `appointments` tables, PK/FK/UK constraints, indexes, and `ON DELETE CASCADE` relationships | [er-diagram.mmd](docs/diagrams/er-diagram.mmd) | [er-diagram.puml](docs/diagrams/plantuml/er-diagram.puml) |
| **Patient Registration Sequence** | `POST /api/patients` payload parsing, validation, email uniqueness guard, and persistence | [sequence-patient-registration.mmd](docs/diagrams/sequence-patient-registration.mmd) | [sequence-patient-registration.puml](docs/diagrams/plantuml/sequence-patient-registration.puml) |
| **Doctor Availability Sequence** | `GET /api/doctors/<id>/slots` schedule lookup, active booking exclusion, and available slot calculation | [sequence-doctor-availability.mmd](docs/diagrams/sequence-doctor-availability.mmd) | [sequence-doctor-availability.puml](docs/diagrams/plantuml/sequence-doctor-availability.puml) |
| **Appointment Booking Sequence** | `POST /api/appointments` patient/doctor validation, schedule checks, and 3-way conflict prevention | [sequence-appointment-booking.mmd](docs/diagrams/sequence-appointment-booking.mmd) | [sequence-appointment-booking.puml](docs/diagrams/plantuml/sequence-appointment-booking.puml) |
| **Appointment Cancellation Sequence** | `DELETE /api/appointments/<id>` state guard (`scheduled`/`confirmed`), reason validation, and slot release | [sequence-appointment-cancellation.mmd](docs/diagrams/sequence-appointment-cancellation.mmd) | [sequence-appointment-cancellation.puml](docs/diagrams/plantuml/sequence-appointment-cancellation.puml) |

For full class boundary tables, design decision rationales, state machine diagrams, and the cross-view traceability matrix, see [docs/architecture.md](docs/architecture.md) and [docs/refactoring-report.md](docs/refactoring-report.md).

---

## Project Structure

```text
refactoring-nested-controllers/
├── .github/
│   └── workflows/
│       └── ci.yml                       # GitHub Actions CI (runs Pytest on push & PR)
├── app/
│   ├── __init__.py                      # Application factory, DI wiring & error handlers
│   ├── config.py                        # Environment-based configuration loader
│   ├── controllers/
│   │   ├── base_controller.py
│   │   ├── patient_controller.py
│   │   ├── doctor_controller.py
│   │   └── appointment_controller.py
│   ├── database/
│   │   ├── connection.py                # SQLite DatabaseManager & schema DDL
│   │   └── seed.py                      # Demo doctors, patients & appointments seeder
│   ├── models/
│   │   ├── patient.py
│   │   ├── doctor.py
│   │   └── appointment.py
│   ├── repositories/
│   │   ├── base.py                      # Repository Protocol interfaces
│   │   ├── patient_repository.py
│   │   ├── doctor_repository.py
│   │   └── appointment_repository.py
│   ├── routes/
│   │   ├── router.py                    # Flat REST API routes (/api/...)
│   │   └── web.py                       # Frontend dashboard route (/)
│   ├── services/
│   │   ├── patient_service.py
│   │   ├── doctor_service.py
│   │   └── appointment_service.py
│   ├── static/
│   │   ├── css/styles.css
│   │   └── js/app.js
│   ├── templates/
│   │   └── index.html
│   └── utils/
│       ├── response.py                  # AppError hierarchy & JSON response builders
│       └── validators.py                # Reusable pure validation helpers
├── docs/
│   ├── architecture.md                  # Full UML architecture, boundaries & design decisions
│   ├── refactoring-report.md            # Legacy vs. refactored comparison & metrics
│   └── diagrams/
│       ├── class-diagram.mmd
│       ├── er-diagram.mmd
│       ├── sequence-patient-registration.mmd
│       ├── sequence-doctor-availability.mmd
│       ├── sequence-appointment-booking.mmd
│       ├── sequence-appointment-cancellation.mmd
│       └── plantuml/
│           ├── class-diagram.puml
│           ├── er-diagram.puml
│           ├── sequence-patient-registration.puml
│           ├── sequence-doctor-availability.puml
│           ├── sequence-appointment-booking.puml
│           └── sequence-appointment-cancellation.puml
├── legacy/
│   └── nested_router.py                 # Legacy nested-condition router (for comparison)
├── tests/
│   ├── conftest.py
│   ├── test_patients.py
│   ├── test_doctors.py
│   ├── test_appointments.py
│   ├── test_error_handling.py
│   └── test_refactoring.py
├── .env.example
├── .gitignore
├── LICENSE
├── README.md
├── requirements.txt
└── run.py                               # Single-command runner
```

---

## Quick Start (One-Command Run)

### 1. Prerequisites
- **Python 3.11+**

### 2. Setup Virtual Environment & Dependencies

**Windows (PowerShell):**
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**macOS / Linux:**
```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Run the Application (One Command)
```bash
python run.py
```

Open your browser at **http://127.0.0.1:5000/** to access the Hospital Dashboard, or send requests to **http://127.0.0.1:5000/api/...**.

> On first startup, `SEED_DEMO_DATA=true` automatically initializes `data/hospital.db` with sample specialists, patients, and appointments so the dashboard is immediately ready to explore.

---

## Environment Configuration

Copy `.env.example` to `.env` to customize settings outside the source code:

```bash
cp .env.example .env
```

| Variable | Default | Description |
| --- | --- | --- |
| `FLASK_ENV` | `development` | Runtime environment (`development`, `production`) |
| `FLASK_HOST` | `127.0.0.1` | Bind host address |
| `FLASK_PORT` | `5000` | HTTP server port |
| `FLASK_DEBUG` | `false` | Enable Flask debug mode (`true` / `false`) |
| `SECRET_KEY` | `dev-hospital-booking-secret-key` | Flask secret key |
| `DATABASE_PATH` | `data/hospital.db` | SQLite database file path (or `:memory:`) |
| `SEED_DEMO_DATA` | `true` | Seed sample data when database is empty |
| `LOG_LEVEL` | `INFO` | Logging level (`DEBUG`, `INFO`, `WARNING`, `ERROR`) |
| `HOSPITAL_NAME` | `CarePulse General Hospital` | Hospital display name in UI & health endpoint |

---

## API Reference

### System & Dashboard
| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/api/health` | Service health check |
| `GET` | `/api/dashboard/summary` | Aggregate counts for patients, doctors, and appointments |

### Patients
| Method | Endpoint | Description | Status Codes |
| --- | --- | --- | --- |
| `POST` | `/api/patients` | Register a new patient | `201`, `400`, `409` |
| `GET` | `/api/patients` | List patients (`?search=...&active=true\|false`) | `200`, `400` |
| `GET` | `/api/patients/<id>` | Get patient by ID | `200`, `404` |
| `PUT` | `/api/patients/<id>` | Update patient details | `200`, `400`, `404`, `409` |
| `DELETE` | `/api/patients/<id>` | Delete patient (blocked if active appointments exist) | `200`, `400`, `404` |

### Doctors & Availability
| Method | Endpoint | Description | Status Codes |
| --- | --- | --- | --- |
| `POST` | `/api/doctors` | Register a new doctor | `201`, `400`, `409` |
| `GET` | `/api/doctors` | List doctors (`?specialization=...&available=true\|false&search=...`) | `200`, `400` |
| `GET` | `/api/doctors/specializations` | List distinct specializations | `200` |
| `GET` | `/api/doctors/<id>` | Get doctor profile | `200`, `404` |
| `PUT` | `/api/doctors/<id>` | Update doctor profile | `200`, `400`, `404`, `409` |
| `PATCH` | `/api/doctors/<id>/availability` | Update availability flag, working days, or slots | `200`, `400`, `404` |
| `GET` | `/api/doctors/<id>/slots?date=YYYY-MM-DD` | Get available vs. booked slots for a date | `200`, `400`, `404` |

### Appointments
| Method | Endpoint | Description | Status Codes |
| --- | --- | --- | --- |
| `POST` | `/api/appointments` | Book a conflict-free appointment | `201`, `400`, `404`, `409` |
| `GET` | `/api/appointments` | List appointments (`?patient_id=&doctor_id=&status=&date=`) | `200`, `400` |
| `GET` | `/api/appointments/<id>` | Get appointment details | `200`, `404` |
| `PATCH` | `/api/appointments/<id>/status` | Transition appointment status | `200`, `400`, `404` |
| `DELETE` | `/api/appointments/<id>` | Cancel an active appointment | `200`, `400`, `404` |

#### Example: Book an Appointment
```bash
curl -X POST http://127.0.0.1:5000/api/appointments \
  -H "Content-Type: application/json" \
  -d '{
    "patient_id": "pat-001",
    "doctor_id": "doc-cardio-01",
    "appointment_date": "2026-12-14",
    "time_slot": "10:00",
    "reason": "Annual cardiac consultation",
    "notes": "Bring latest lab work"
  }'
```

---

## Testing & CI Automation

Run the full automated Pytest suite from the project root:

```bash
pytest -v
```

### Continuous Integration
GitHub Actions is configured in [.github/workflows/ci.yml](.github/workflows/ci.yml) to automatically install dependencies, run `pytest -v`, and perform an application smoke check on every push and pull request across Python `3.11` and `3.12`.

---

## Documentation

- [Architecture & UML Mapping](docs/architecture.md) — UML Class Diagram, ER Diagram, Sequence Diagrams, Class Boundaries, Design Decisions, and Traceability Matrix
- [Diagrams Directory](docs/diagrams/) — Standalone Mermaid (`.mmd`) and PlantUML (`.puml`) diagram sources
- [Refactoring Report](docs/refactoring-report.md) — Legacy nested-router analysis and refactoring verification

---

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
