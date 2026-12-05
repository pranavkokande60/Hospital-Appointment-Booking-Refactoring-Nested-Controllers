# Architecture & System Design

This document describes the architecture of **Hospital Appointment Booking System – Refactoring Nested Controllers**, comparing the legacy monolithic router against the refactored modular, class-based architecture.

## 1. Legacy Architecture (Before Refactoring)

In `legacy/nested_router.py`, a single Flask view function (`bloated_nested_router`) handles URL routing, HTTP verb branching, payload validation, conflict detection, and in-memory dictionary mutations inside deeply nested `if / elif / else` statements.

```mermaid
flowchart TD
    Client["HTTP Client"] --> LegacyApp["Legacy Flask App"]
    LegacyApp --> Monolith["bloated_nested_router()"]
    Monolith --> Branch{"resource == patients / doctors / appointments?"}
    Branch -->|"patients"| PatNest["Nested Method & Validation Branches"]
    Branch -->|"doctors"| DocNest["Nested Filter & Availability Branches"]
    Branch -->|"appointments"| ApptNest["Nested Conflict, Slot & Status Branches"]
    PatNest --> PatDB[("patients_db dict")]
    DocNest --> DocDB[("doctors_db dict")]
    ApptNest --> ApptDB[("appointments_db dict")]
```

## 2. Refactored Layered Architecture (After Refactoring)

The production application in `app/` separates HTTP transport, business logic, domain entities, and SQLite persistence using explicit layers wired via dependency injection in `app/__init__.py`.

```mermaid
flowchart LR
    Browser["Hospital Web Dashboard (HTML/CSS/JS)"] --> WebBP["Web Blueprint (app/routes/web.py)"]
    Client["REST API Client"] --> ApiBP["API Blueprint (app/routes/router.py)"]

    ApiBP --> PatCtrl["PatientController"]
    ApiBP --> DocCtrl["DoctorController"]
    ApiBP --> ApptCtrl["AppointmentController"]

    PatCtrl -.->|inherits| BaseCtrl["BaseController"]
    DocCtrl -.->|inherits| BaseCtrl
    ApptCtrl -.->|inherits| BaseCtrl

    PatCtrl --> PatSvc["PatientService"]
    DocCtrl --> DocSvc["DoctorService"]
    DocCtrl --> ApptSvc["AppointmentService"]
    ApptCtrl --> ApptSvc

    ApptSvc --> PatSvc
    ApptSvc --> DocSvc

    PatSvc --> PatRepo["SQLitePatientRepository"]
    DocSvc --> DocRepo["SQLiteDoctorRepository"]
    ApptSvc --> ApptRepo["SQLiteAppointmentRepository"]

    PatRepo --> DB[("SQLite DatabaseManager")]
    DocRepo --> DB
    ApptRepo --> DB
```

## 3. Database Entity-Relationship Model

```mermaid
erDiagram
    PATIENTS {
        TEXT id PK
        TEXT name
        TEXT email UK
        TEXT phone
        INTEGER age
        TEXT gender
        TEXT blood_group
        TEXT medical_notes
        INTEGER is_active
        TEXT created_at
        TEXT updated_at
    }

    DOCTORS {
        TEXT id PK
        TEXT name
        TEXT email UK
        TEXT phone
        TEXT specialization
        TEXT department
        INTEGER experience_years
        REAL consultation_fee
        TEXT available_days
        TEXT available_slots
        INTEGER is_available
        TEXT created_at
        TEXT updated_at
    }

    APPOINTMENTS {
        TEXT id PK
        TEXT patient_id FK
        TEXT doctor_id FK
        TEXT appointment_date
        TEXT time_slot
        TEXT reason
        TEXT notes
        TEXT cancellation_reason
        TEXT status
        TEXT created_at
        TEXT updated_at
    }

    PATIENTS ||--o{ APPOINTMENTS : books
    DOCTORS ||--o{ APPOINTMENTS : conducts
```

## 4. Appointment Booking & Conflict-Prevention Sequence

```mermaid
sequenceDiagram
    actor User
    participant Router as "Router (router.py)"
    participant Controller as "AppointmentController"
    participant Service as "AppointmentService"
    participant PatientSvc as "PatientService"
    participant DoctorSvc as "DoctorService"
    participant Repo as "SQLiteAppointmentRepository"

    User->>Router: POST /api/appointments
    Router->>Controller: book_appointment()
    Controller->>Controller: get_json_body() & require_fields()
    Controller->>Service: book_appointment(payload)
    Service->>PatientSvc: get_patient(patient_id)
    Service->>DoctorSvc: get_doctor(doctor_id)

    alt Doctor unavailable or off-day or invalid slot
        Service-->>Controller: raise InvalidOperationError (400)
        Controller-->>User: 400 JSON Error Response
    else Doctor & slot valid
        Service->>Repo: find_active_doctor_slot(doctor_id, date, slot)
        alt Duplicate or doctor slot conflict
            Repo-->>Service: existing Appointment
            Service-->>Controller: raise ConflictError (409)
            Controller-->>User: 409 JSON Conflict Response
        else Slot free for doctor
            Service->>Repo: find_active_patient_slot(patient_id, date, slot)
            alt Patient overlap exists
                Repo-->>Service: existing Appointment
                Service-->>Controller: raise ConflictError (409)
                Controller-->>User: 409 JSON Conflict Response
            else Conflict-free
                Service->>Repo: save(Appointment)
                Repo-->>Service: enriched Appointment
                Service-->>Controller: Appointment
                Controller-->>User: 201 Created JSON Response
            end
        end
    end
```

## 5. Layer Responsibilities

| Layer | Location | Responsibility |
| --- | --- | --- |
| **Configuration** | `app/config.py` | Loads `.env` and environment variables into `AppConfig`. |
| **Routing** | `app/routes/` | Flat URL rules delegating to controllers and rendering dashboard HTML. |
| **Controllers** | `app/controllers/` | Request parsing, required-field checks, HTTP status mapping, and centralized error wrapping. |
| **Services** | `app/services/` | Domain rules, guard clauses, conflict checks, and status transitions. |
| **Repositories** | `app/repositories/` | Parameterized SQLite queries and row-to-model mapping behind `Protocol` contracts. |
| **Models** | `app/models/` | Typed dataclasses (`Patient`, `Doctor`, `Appointment`) and `AppointmentStatus` state machine. |
| **Utilities** | `app/utils/` | Reusable validators, `AppError` hierarchy, and standardized JSON envelopes. |
