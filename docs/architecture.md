# Architecture & UML Mapping Documentation

This document provides the complete **UML Architecture Mapping** for the **Hospital Appointment Booking System** (`app/`), aligning the actual Python/Flask source code and SQLite database schema across structural (**UML Class Diagram**), data (**Entity-Relationship Diagram**), and behavioral (**UML Sequence Diagrams**) views.

---

## Diagram Artifacts Index

All standalone diagram sources are stored in [`docs/diagrams/`](diagrams/) in both **Mermaid** (`.mmd`, rendered natively on GitHub) and **PlantUML** (`.puml`) formats:

| Diagram | Purpose | Mermaid Source | PlantUML Source |
| :--- | :--- | :--- | :--- |
| **UML Class Diagram** | Domain models, controllers, services, repository protocols, SQLite repositories, error hierarchy, and conceptual `Admin` actor boundaries | [class-diagram.mmd](diagrams/class-diagram.mmd) | [class-diagram.puml](diagrams/plantuml/class-diagram.puml) |
| **ER Diagram** | SQLite entities (`patients`, `doctors`, `appointments`), PK/FK/UK constraints, indexes, and cascade rules | [er-diagram.mmd](diagrams/er-diagram.mmd) | [er-diagram.puml](diagrams/plantuml/er-diagram.puml) |
| **Patient Registration Sequence** | `POST /api/patients` validation, email uniqueness guard, persistence, and `201`/`400`/`409` responses | [sequence-patient-registration.mmd](diagrams/sequence-patient-registration.mmd) | [sequence-patient-registration.puml](diagrams/plantuml/sequence-patient-registration.puml) |
| **Doctor Availability Sequence** | `GET /api/doctors/<id>/slots` schedule lookup, active-slot filtering, and available slot computation | [sequence-doctor-availability.mmd](diagrams/sequence-doctor-availability.mmd) | [sequence-doctor-availability.puml](diagrams/plantuml/sequence-doctor-availability.puml) |
| **Appointment Booking Sequence** | `POST /api/appointments` multi-layer validation, schedule verification, and 3-way conflict prevention | [sequence-appointment-booking.mmd](diagrams/sequence-appointment-booking.mmd) | [sequence-appointment-booking.puml](diagrams/plantuml/sequence-appointment-booking.puml) |
| **Appointment Cancellation Sequence** | `DELETE /api/appointments/<id>` state guard, cancellation reason validation, and slot release | [sequence-appointment-cancellation.mmd](diagrams/sequence-appointment-cancellation.mmd) | [sequence-appointment-cancellation.puml](diagrams/plantuml/sequence-appointment-cancellation.puml) |

---

## 1. System Architecture Overview

The application replaces the legacy monolithic nested router ([`legacy/nested_router.py`](../legacy/nested_router.py)) with a **strictly layered, dependency-injected Flask architecture** assembled inside `create_app()` in [`app/__init__.py`](../app/__init__.py).

```mermaid
flowchart LR
    UI["Clinical Web Dashboard (HTML/CSS/JS)"] --> WebBP["Web Blueprint (app/routes/web.py)"]
    Client["REST API Client / Admin Operator"] --> ApiBP["API Blueprint (app/routes/router.py)"]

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

    PatSvc --> PatProto["PatientRepository (Protocol)"]
    PatSvc -.-> ApptProto["AppointmentRepository (Protocol)"]
    DocSvc --> DocProto["DoctorRepository (Protocol)"]
    ApptSvc --> ApptProto

    PatProto <|.. PatRepo["SQLitePatientRepository"]
    DocProto <|.. DocRepo["SQLiteDoctorRepository"]
    ApptProto <|.. ApptRepo["SQLiteAppointmentRepository"]

    PatRepo --> DB[("DatabaseManager (SQLite)")]
    DocRepo --> DB
    ApptRepo --> DB
```

### Architectural Layers & Dependency Direction

Dependencies flow strictly inward/downward from transport to persistence, with services depending on `Protocol` interfaces rather than concrete SQLite classes (**Dependency Inversion Principle**):

1. **Configuration (`app/config.py`)**: Loads `.env` and environment variables into an immutable `AppConfig` dataclass (`host`, `port`, `database_path`, `seed_demo_data`, `log_level`, `hospital_name`).
2. **Routing (`app/routes/router.py`, `app/routes/web.py`)**: Maps flat `Blueprint.add_url_rule()` endpoints directly to controller methods with zero nested conditional branches; serves the dashboard UI at `/`.
3. **Controllers (`app/controllers/`)**: Adapt HTTP requests to service calls via `BaseController` helpers (`get_json_body`, `require_fields`, `get_query_param`, `ok`, `created`, `handle_action`).
4. **Services (`app/services/`)**: Enforce domain rules, input validation, schedule checks, conflict detection, and appointment lifecycle transitions.
5. **Models (`app/models/`)**: Define typed domain dataclasses (`Patient`, `Doctor`, `Appointment`) and `StrEnum` state definitions (`Gender`, `AppointmentStatus`).
6. **Repositories & Database (`app/repositories/`, `app/database/`)**: Define `Protocol` contracts (`PatientRepository`, `DoctorRepository`, `AppointmentRepository`), implement parameterized SQLite queries, and manage transactional connections via `DatabaseManager`.
7. **Utilities (`app/utils/`)**: Provide pure validators (`validators.py`), the `AppError` exception hierarchy, and standardized JSON response envelopes (`response.py`).

---

## 2. UML Class Diagram

Source files: [`docs/diagrams/class-diagram.mmd`](diagrams/class-diagram.mmd) | [`docs/diagrams/plantuml/class-diagram.puml`](diagrams/plantuml/class-diagram.puml)

```mermaid
classDiagram
    direction TB

    namespace Conceptual_Actors {
        class Admin {
            <<conceptual role>>
            +role: str = "Hospital Administrator"
            +managePatients()
            +manageDoctors()
            +toggleDoctorAvailability()
            +manageAppointmentStatuses()
            +viewDashboardSummary()
        }
    }
    note for Admin "Conceptual operator role only; not a persisted model or DB table in app/models/ or SCHEMA_SQL."

    namespace Controllers_Layer {
        class BaseController {
            <<base class>>
            #_logger: Logger
            +get_json_body(required: bool) dict~str, Any~
            +require_fields(data: dict, fields: Sequence~str~) None
            +get_query_param(name: str) str?
            +ok(data: Any, message: str) tuple~Response, int~
            +created(data: Any, message: str) tuple~Response, int~
            +handle_action(action: Callable) tuple~Response, int~
        }

        class PatientController {
            -_patient_service: PatientService
            +register_patient() tuple~Response, int~
            +list_patients() tuple~Response, int~
            +get_patient(patient_id: str) tuple~Response, int~
            +update_patient(patient_id: str) tuple~Response, int~
            +delete_patient(patient_id: str) tuple~Response, int~
        }

        class DoctorController {
            -_doctor_service: DoctorService
            -_appointment_service: AppointmentService
            +register_doctor() tuple~Response, int~
            +list_doctors() tuple~Response, int~
            +list_specializations() tuple~Response, int~
            +get_doctor(doctor_id: str) tuple~Response, int~
            +update_doctor(doctor_id: str) tuple~Response, int~
            +update_availability(doctor_id: str) tuple~Response, int~
            +get_doctor_slots(doctor_id: str) tuple~Response, int~
        }

        class AppointmentController {
            -_appointment_service: AppointmentService
            +book_appointment() tuple~Response, int~
            +list_appointments() tuple~Response, int~
            +get_appointment(appointment_id: str) tuple~Response, int~
            +update_appointment_status(appointment_id: str) tuple~Response, int~
            +cancel_appointment(appointment_id: str) tuple~Response, int~
            +get_dashboard_summary() tuple~Response, int~
        }
    }

    namespace Services_Layer {
        class PatientService {
            -_repo: PatientRepository
            -_appointment_repo: AppointmentRepository?
            +register_patient(payload: dict~str, Any~) Patient
            +get_patient(patient_id: str) Patient
            +list_patients(search: str?, active: str?) list~Patient~
            +update_patient(patient_id: str, payload: dict~str, Any~) Patient
            +delete_patient(patient_id: str) Patient
        }

        class DoctorService {
            -_repo: DoctorRepository
            +register_doctor(payload: dict~str, Any~) Doctor
            +get_doctor(doctor_id: str) Doctor
            +list_doctors(specialization: str?, available: str?, search: str?) list~Doctor~
            +list_specializations() list~str~
            +update_doctor(doctor_id: str, payload: dict~str, Any~) Doctor
            +update_availability(doctor_id: str, payload: dict~str, Any~) Doctor
        }

        class AppointmentService {
            -_repo: AppointmentRepository
            -_patient_service: PatientService
            -_doctor_service: DoctorService
            +book_appointment(payload: dict~str, Any~) Appointment
            -_ensure_no_booking_conflicts(patient_id, doctor_id, date, slot) None
            +get_doctor_slots_for_date(doctor_id: str, appointment_date: str) dict~str, Any~
            +get_appointment(appointment_id: str) Appointment
            +list_appointments(patient_id?, doctor_id?, status?, appointment_date?) list~Appointment~
            +update_appointment_status(appointment_id: str, status_value: Any, cancellation_reason: Any) Appointment
            +cancel_appointment(appointment_id: str, cancellation_reason: Any) Appointment
            +get_dashboard_summary() dict~str, Any~
        }
    }

    namespace Domain_Models {
        class Gender {
            <<enumeration>>
            MALE = "male"
            FEMALE = "female"
            OTHER = "other"
        }

        class Patient {
            <<dataclass>>
            +id: str
            +name: str
            +email: str
            +phone: str
            +age: int
            +gender: str
            +blood_group: str?
            +medical_notes: str?
            +is_active: bool
            +created_at: str
            +updated_at: str
            +to_dict() dict~str, Any~
        }

        class Doctor {
            <<dataclass>>
            +id: str
            +name: str
            +email: str
            +phone: str
            +specialization: str
            +department: str
            +experience_years: int
            +consultation_fee: float
            +available_days: list~str~
            +available_slots: list~str~
            +is_available: bool
            +created_at: str
            +updated_at: str
            +to_dict() dict~str, Any~
        }

        class AppointmentStatus {
            <<enumeration>>
            SCHEDULED = "scheduled"
            CONFIRMED = "confirmed"
            COMPLETED = "completed"
            CANCELLED = "cancelled"
            NO_SHOW = "no_show"
        }

        class Appointment {
            <<dataclass>>
            +id: str
            +patient_id: str
            +doctor_id: str
            +appointment_date: str
            +time_slot: str
            +reason: str
            +status: str
            +notes: str?
            +cancellation_reason: str?
            +patient_name: str?
            +doctor_name: str?
            +doctor_specialization: str?
            +created_at: str
            +updated_at: str
            +to_dict() dict~str, Any~
        }
    }

    namespace Repositories_And_Database {
        class PatientRepository {
            <<interface>>
            +save(patient: Patient) Patient
            +get_by_id(patient_id: str) Patient?
            +get_by_email(email: str) Patient?
            +list_all(search: str?, is_active: bool?) list~Patient~
            +delete(patient_id: str) Patient?
        }

        class DoctorRepository {
            <<interface>>
            +save(doctor: Doctor) Doctor
            +get_by_id(doctor_id: str) Doctor?
            +get_by_email(email: str) Doctor?
            +list_all(specialization: str?, is_available: bool?, search: str?) list~Doctor~
            +list_specializations() list~str~
            +delete(doctor_id: str) Doctor?
        }

        class AppointmentRepository {
            <<interface>>
            +save(appointment: Appointment) Appointment
            +get_by_id(appointment_id: str) Appointment?
            +list_all(patient_id?, doctor_id?, status?, appointment_date?) list~Appointment~
            +find_active_doctor_slot(doctor_id, date, slot, exclude_id?) Appointment?
            +find_active_patient_slot(patient_id, date, slot, exclude_id?) Appointment?
            +count_by_status() dict~str, int~
        }

        class SQLitePatientRepository {
            -_db: DatabaseManager
            -_row_to_patient(row: Row)$ Patient
            +save(patient: Patient) Patient
            +get_by_id(patient_id: str) Patient?
            +get_by_email(email: str) Patient?
            +list_all(search: str?, is_active: bool?) list~Patient~
            +delete(patient_id: str) Patient?
        }

        class SQLiteDoctorRepository {
            -_db: DatabaseManager
            -_row_to_doctor(row: Row)$ Doctor
            +save(doctor: Doctor) Doctor
            +get_by_id(doctor_id: str) Doctor?
            +get_by_email(email: str) Doctor?
            +list_all(specialization?, is_available?, search?) list~Doctor~
            +list_specializations() list~str~
            +delete(doctor_id: str) Doctor?
        }

        class SQLiteAppointmentRepository {
            -_db: DatabaseManager
            -_row_to_appointment(row: Row)$ Appointment
            -_find_active_conflict(col, entity_id, date, slot, exclude_id?) Appointment?
            +save(appointment: Appointment) Appointment
            +get_by_id(appointment_id: str) Appointment?
            +list_all(patient_id?, doctor_id?, status?, appointment_date?) list~Appointment~
            +find_active_doctor_slot(doctor_id, date, slot, exclude_id?) Appointment?
            +find_active_patient_slot(patient_id, date, slot, exclude_id?) Appointment?
            +count_by_status() dict~str, int~
        }

        class DatabaseManager {
            +db_path: str
            -_memory_conn: Connection?
            -_create_connection() Connection
            +session() Iterator~Connection~
            +initialize_schema() None
            +close() None
        }
    }

    namespace Error_Handling_And_Config {
        class AppConfig {
            <<frozen dataclass>>
            +env: str
            +host: str
            +port: int
            +debug: bool
            +testing: bool
            +secret_key: str
            +database_path: str
            +seed_demo_data: bool
            +log_level: str
            +hospital_name: str
            +to_flask_mapping() dict~str, object~
        }

        class AppError {
            +status_code: int
            +error_code: str
            +message: str
            +details: Any
        }
        class ValidationError {
            +status_code = 400
            +error_code = "VALIDATION_ERROR"
        }
        class NotFoundError {
            +status_code = 404
            +error_code = "NOT_FOUND"
        }
        class ConflictError {
            +status_code = 409
            +error_code = "CONFLICT_ERROR"
        }
        class InvalidOperationError {
            +status_code = 400
            +error_code = "INVALID_OPERATION"
        }
    }

    BaseController <|-- PatientController
    BaseController <|-- DoctorController
    BaseController <|-- AppointmentController
    AppError <|-- ValidationError
    AppError <|-- NotFoundError
    AppError <|-- ConflictError
    AppError <|-- InvalidOperationError

    PatientRepository <|.. SQLitePatientRepository
    DoctorRepository <|.. SQLiteDoctorRepository
    AppointmentRepository <|.. SQLiteAppointmentRepository

    Admin ..> PatientController : manages patients
    Admin ..> DoctorController : registers & updates availability
    Admin ..> AppointmentController : reviews KPIs & transitions status

    PatientController --> "1" PatientService : delegates
    DoctorController --> "1" DoctorService : delegates
    DoctorController --> "1" AppointmentService : slot availability
    AppointmentController --> "1" AppointmentService : delegates
    BaseController ..> AppError : catches & formats

    AppointmentService --> "1" PatientService : verifies patient
    AppointmentService --> "1" DoctorService : verifies schedule
    PatientService --> "1" PatientRepository : persists via
    PatientService --> "0..1" AppointmentRepository : active booking guard
    DoctorService --> "1" DoctorRepository : persists via
    AppointmentService --> "1" AppointmentRepository : persists & checks conflicts

    SQLitePatientRepository --> "1" DatabaseManager : queries via
    SQLiteDoctorRepository --> "1" DatabaseManager : queries via
    SQLiteAppointmentRepository --> "1" DatabaseManager : queries via

    Patient "1" -- "0..*" Appointment : books
    Doctor "1" -- "0..*" Appointment : conducts
    Patient ..> Gender : validates against
    Appointment ..> AppointmentStatus : lifecycle state

    PatientService ..> Patient : manages
    DoctorService ..> Doctor : manages
    AppointmentService ..> Appointment : manages
```

---

## 3. Class Boundaries & Responsibilities

Each component owns a single, well-defined responsibility and respects strict layer boundaries:

### Conceptual Operator Boundary (`Admin`)

| Component | Role Type | Primary Responsibilities | Explicit Boundary |
| :--- | :--- | :--- | :--- |
| **`Admin`** | Conceptual Actor (`<<conceptual role>>`) | Clinical operator/staff workflows in the dashboard UI & REST API: registering doctors, toggling doctor availability/schedules, reviewing `/api/dashboard/summary` KPIs, managing patient records, and updating appointment statuses. | **Not a persisted class or SQLite table.** The current codebase exposes administrative operations directly without an `admins` table or authentication layer; adding role-based auth later can introduce an `Admin` entity without changing existing service interfaces. |

### HTTP Controller Boundary (`app/controllers/`)

| Class | Source File | Owns (Responsibilities) | Deliberately Excludes (Boundary) |
| :--- | :--- | :--- | :--- |
| **`BaseController`** | `app/controllers/base_controller.py` | JSON body extraction (`get_json_body`), top-level required key checks (`require_fields`), query parameter trimming (`get_query_param`), `200`/`201` envelope formatting (`ok`, `created`), and centralized exception translation (`handle_action`). | Contains zero domain rules, SQL queries, or entity definitions. |
| **`PatientController`** | `app/controllers/patient_controller.py` | Translates `/api/patients` HTTP calls (`POST`, `GET`, `PUT`, `DELETE`) into `PatientService` invocations and serializes `Patient.to_dict()`. | Does not validate email regexes, check uniqueness, or query `patients` directly. |
| **`DoctorController`** | `app/controllers/doctor_controller.py` | Translates `/api/doctors` HTTP calls (registration, listing, specializations, updates, availability patches, and date-slot queries) into `DoctorService` and `AppointmentService` calls. | Does not compute slot availability or execute SQL; delegates `/slots` to `AppointmentService.get_doctor_slots_for_date()`. |
| **`AppointmentController`** | `app/controllers/appointment_controller.py` | Translates `/api/appointments` and `/api/dashboard/summary` HTTP calls into `AppointmentService` calls. | Does not enforce booking conflict rules or status transition state machines. |

### Domain Service Boundary (`app/services/`)

| Class | Source File | Owns (Responsibilities) | Deliberately Excludes (Boundary) |
| :--- | :--- | :--- | :--- |
| **`PatientService`** | `app/services/patient_service.py` | Field-level validation via `validators.py`, email uniqueness check (`409 ConflictError`), UUID/UTC timestamp assignment, partial updates, and the active-appointment delete guard (`InvalidOperationError`). | Does not read Flask `request` objects or write SQL statements. |
| **`DoctorService`** | `app/services/doctor_service.py` | Doctor profile validation, default schedule fallback (`DEFAULT_AVAILABLE_DAYS`, `DEFAULT_AVAILABLE_SLOTS`), email uniqueness check, availability toggling, and working-day/slot updates. | Does not inspect individual bookings or compute free slots for a date. |
| **`AppointmentService`** | `app/services/appointment_service.py` | End-to-end booking orchestration: verifies active patient (`PatientService`), verifies doctor availability/day/slot (`DoctorService`), enforces 3-way conflict prevention (`_ensure_no_booking_conflicts`), computes per-date available slots, enforces `ALLOWED_STATUS_TRANSITIONS` & `CANCELLABLE_STATUSES`, and aggregates dashboard KPIs. | Does not couple directly to `sqlite3` or HTTP transport. |

### Domain Model Boundary (`app/models/`)

| Class / Enum | Source File | Owns (Responsibilities) |
| :--- | :--- | :--- |
| **`Patient`**, **`Gender`** | `app/models/patient.py` | Typed patient attributes (`id`, `name`, `email`, `phone`, `age`, `gender`, `blood_group`, `medical_notes`, `is_active`, timestamps) and `to_dict()`. |
| **`Doctor`** | `app/models/doctor.py` | Typed doctor profile and schedule defaults (`DEFAULT_AVAILABLE_DAYS`, `DEFAULT_AVAILABLE_SLOTS`), `to_dict()`. |
| **`Appointment`**, **`AppointmentStatus`** | `app/models/appointment.py` | Typed appointment entity (including joined read-only display fields `patient_name`, `doctor_name`, `doctor_specialization`), `ACTIVE_BOOKING_STATUSES`, `CANCELLABLE_STATUSES`, and `ALLOWED_STATUS_TRANSITIONS`. |

### Persistence & Infrastructure Boundary (`app/repositories/`, `app/database/`, `app/utils/`)

| Component | Source File | Owns (Responsibilities) |
| :--- | :--- | :--- |
| **`PatientRepository` / `DoctorRepository` / `AppointmentRepository`** | `app/repositories/base.py` | Structural `Protocol` contracts decoupling services from storage implementations. |
| **`SQLitePatientRepository` / `SQLiteDoctorRepository` / `SQLiteAppointmentRepository`** | `app/repositories/*_repository.py` | Parameterized SQLite `INSERT ... ON CONFLICT(id) DO UPDATE`, filtered `SELECT` queries, JSON serialization of `available_days`/`available_slots`, `LEFT JOIN` enrichment for appointments, and `_row_to_*` mapping. |
| **`DatabaseManager`** | `app/database/connection.py` | Connection lifecycle (file-backed or persistent `:memory:`), `PRAGMA foreign_keys = ON`, transactional `session()` context manager with commit/rollback, and `SCHEMA_SQL` initialization. |
| **`AppError` hierarchy & `validators`** | `app/utils/response.py`, `app/utils/validators.py` | Typed domain/HTTP exceptions (`400`, `404`, `409`), standardized JSON envelopes, and reusable pure input validators. |

---

## 4. Database Entity-Relationship Diagram

Source files: [`docs/diagrams/er-diagram.mmd`](diagrams/er-diagram.mmd) | [`docs/diagrams/plantuml/er-diagram.puml`](diagrams/plantuml/er-diagram.puml)

Defined in `SCHEMA_SQL` inside [`app/database/connection.py`](../app/database/connection.py):

```mermaid
erDiagram
    PATIENTS {
        TEXT id PK "UUID primary key"
        TEXT name "NOT NULL"
        TEXT email UK "NOT NULL, UNIQUE"
        TEXT phone "NOT NULL"
        INTEGER age "NOT NULL (0..120)"
        TEXT gender "NOT NULL (male|female|other)"
        TEXT blood_group "Nullable (A+/A-/B+/B-/AB+/AB-/O+/O-)"
        TEXT medical_notes "Nullable"
        INTEGER is_active "NOT NULL DEFAULT 1 (boolean 0/1)"
        TEXT created_at "NOT NULL (ISO-8601 UTC)"
        TEXT updated_at "NOT NULL (ISO-8601 UTC)"
    }

    DOCTORS {
        TEXT id PK "UUID primary key"
        TEXT name "NOT NULL"
        TEXT email UK "NOT NULL, UNIQUE"
        TEXT phone "NOT NULL"
        TEXT specialization "NOT NULL (indexed)"
        TEXT department "NOT NULL"
        INTEGER experience_years "NOT NULL DEFAULT 1"
        REAL consultation_fee "NOT NULL DEFAULT 100.0"
        TEXT available_days "NOT NULL (JSON weekday array)"
        TEXT available_slots "NOT NULL (JSON HH:MM array)"
        INTEGER is_available "NOT NULL DEFAULT 1 (indexed, boolean 0/1)"
        TEXT created_at "NOT NULL (ISO-8601 UTC)"
        TEXT updated_at "NOT NULL (ISO-8601 UTC)"
    }

    APPOINTMENTS {
        TEXT id PK "UUID primary key"
        TEXT patient_id FK "NOT NULL -> patients.id ON DELETE CASCADE"
        TEXT doctor_id FK "NOT NULL -> doctors.id ON DELETE CASCADE"
        TEXT appointment_date "NOT NULL (YYYY-MM-DD, indexed)"
        TEXT time_slot "NOT NULL (HH:MM, indexed)"
        TEXT reason "NOT NULL"
        TEXT notes "Nullable"
        TEXT cancellation_reason "Nullable"
        TEXT status "NOT NULL (scheduled|confirmed|completed|cancelled|no_show)"
        TEXT created_at "NOT NULL (ISO-8601 UTC)"
        TEXT updated_at "NOT NULL (ISO-8601 UTC)"
    }

    PATIENTS ||--o{ APPOINTMENTS : "books (patient_id)"
    DOCTORS ||--o{ APPOINTMENTS : "conducts (doctor_id)"
```

### Schema Constraints, Indexes & Referential Integrity

| Table | Primary Key | Unique / Foreign Keys | Indexes (`SCHEMA_SQL`) |
| :--- | :--- | :--- | :--- |
| **`patients`** | `id` (`TEXT`) | `email` (`UNIQUE`) | SQLite auto-index on `id` and `email` |
| **`doctors`** | `id` (`TEXT`) | `email` (`UNIQUE`) | `idx_doctors_specialization` on `(specialization, is_available)` |
| **`appointments`** | `id` (`TEXT`) | `patient_id` -> `patients(id) ON DELETE CASCADE`<br>`doctor_id` -> `doctors(id) ON DELETE CASCADE` | `idx_appointments_doctor_slot` on `(doctor_id, appointment_date, time_slot, status)`<br>`idx_appointments_patient_slot` on `(patient_id, appointment_date, time_slot, status)` |

> **Note on `admins`:** No `admins` table exists in `SCHEMA_SQL`. Administrative actions operate on `patients`, `doctors`, and `appointments`.

---

## 5. Sequence Diagrams

### 5.1 Patient Registration (`POST /api/patients`)

Source: [`sequence-patient-registration.mmd`](diagrams/sequence-patient-registration.mmd) | [`sequence-patient-registration.puml`](diagrams/plantuml/sequence-patient-registration.puml)

```mermaid
sequenceDiagram
    autonumber
    actor User as "Patient / Clinical Staff"
    participant Router as "API Blueprint (router.py)"
    participant Ctrl as "PatientController"
    participant Svc as "PatientService"
    participant Val as "Validators (validators.py)"
    participant Repo as "SQLitePatientRepository"
    participant DB as "DatabaseManager (SQLite)"

    User->>Router: POST /api/patients (JSON payload)
    Router->>Ctrl: register_patient()
    Ctrl->>Ctrl: handle_action(action)
    Ctrl->>Ctrl: get_json_body(required=True)

    alt Missing or non-dict JSON body
        Ctrl-->>User: 400 VALIDATION_ERROR
    else Valid JSON object
        Ctrl->>Ctrl: require_fields(payload, ["name", "email", "phone", "age", "gender"])
        alt Missing required top-level field
            Ctrl-->>User: 400 VALIDATION_ERROR (missing_fields)
        else Required keys present
            Ctrl->>Svc: register_patient(payload)
            Svc->>Val: validate_non_empty_str(name), validate_email(), validate_phone(), validate_age(), validate_gender(), validate_blood_group(), validate_optional_str(), validate_boolean()
            alt Field fails domain validation
                Val-->>Svc: raise ValidationError
                Svc-->>Ctrl: propagate ValidationError
                Ctrl-->>User: 400 VALIDATION_ERROR
            else All fields valid
                Svc->>Repo: get_by_email(normalized_email)
                Repo->>DB: SELECT * FROM patients WHERE LOWER(email) = ?
                DB-->>Repo: row or None
                Repo-->>Svc: Patient or None

                alt Email already registered
                    Svc-->>Ctrl: raise ConflictError (409)
                    Ctrl-->>User: 409 CONFLICT_ERROR
                else Email is unique
                    Svc->>Svc: create Patient(id=uuid4(), timestamps=utc_now)
                    Svc->>Repo: save(patient)
                    Repo->>DB: INSERT INTO patients (...) ON CONFLICT(id) DO UPDATE ...
                    DB-->>Repo: committed
                    Repo-->>Svc: Patient
                    Svc-->>Ctrl: Patient
                    Ctrl->>Ctrl: created(data=patient.to_dict())
                    Ctrl-->>User: 201 Created (success=true, data=Patient)
                end
            end
        end
    end
```

### 5.2 Doctor Availability Checking (`GET /api/doctors/<id>/slots`)

Source: [`sequence-doctor-availability.mmd`](diagrams/sequence-doctor-availability.mmd) | [`sequence-doctor-availability.puml`](diagrams/plantuml/sequence-doctor-availability.puml)

> Note: Administrators can also mutate a doctor's availability flag, working days, and consultation slots via `PATCH /api/doctors/<id>/availability` (`DoctorController.update_availability()` -> `DoctorService.update_availability()`).

```mermaid
sequenceDiagram
    autonumber
    actor User as "Patient / Clinical Staff"
    participant Router as "API Blueprint (router.py)"
    participant Ctrl as "DoctorController"
    participant ApptSvc as "AppointmentService"
    participant DocSvc as "DoctorService"
    participant DocRepo as "SQLiteDoctorRepository"
    participant ApptRepo as "SQLiteAppointmentRepository"
    participant DB as "DatabaseManager (SQLite)"

    User->>Router: GET /api/doctors/{doctor_id}/slots?date=YYYY-MM-DD
    Router->>Ctrl: get_doctor_slots(doctor_id)
    Ctrl->>Ctrl: handle_action(action)
    Ctrl->>Ctrl: get_query_param("date") or date.today().isoformat()
    Ctrl->>ApptSvc: get_doctor_slots_for_date(doctor_id, target_date)

    ApptSvc->>DocSvc: get_doctor(doctor_id)
    DocSvc->>DocRepo: get_by_id(doctor_id)
    DocRepo->>DB: SELECT * FROM doctors WHERE id = ?
    DB-->>DocRepo: row or None
    DocRepo-->>DocSvc: Doctor or None

    alt Doctor not found
        DocSvc-->>ApptSvc: raise NotFoundError (404)
        ApptSvc-->>Ctrl: propagate NotFoundError
        Ctrl-->>User: 404 NOT_FOUND
    else Doctor exists
        DocSvc-->>ApptSvc: Doctor
        ApptSvc->>ApptSvc: validate_appointment_date(target_date, allow_past=True)

        alt Invalid ISO date format
            ApptSvc-->>Ctrl: raise ValidationError (400)
            Ctrl-->>User: 400 VALIDATION_ERROR
        else Valid date
            ApptSvc->>ApptSvc: weekday = date.fromisoformat(date).strftime("%A")
            ApptSvc->>ApptSvc: works_on_day = weekday in doctor.available_days
            ApptSvc->>ApptRepo: list_all(doctor_id=doctor.id, appointment_date=normalized_date)
            ApptRepo->>DB: SELECT a.*, p.name, d.name, d.specialization FROM appointments a LEFT JOIN ... WHERE a.doctor_id = ? AND a.appointment_date = ?
            DB-->>ApptRepo: appointment rows
            ApptRepo-->>ApptSvc: list[Appointment]

            ApptSvc->>ApptSvc: booked_slots = sorted({a.time_slot for a if a.status in {"scheduled", "confirmed"}})
            alt Doctor unavailable OR not working on weekday
                ApptSvc->>ApptSvc: available_slots = []
            else Doctor available and works on weekday
                ApptSvc->>ApptSvc: available_slots = [s for s in doctor.available_slots if s not in booked_slots]
            end

            ApptSvc-->>Ctrl: slot_summary dict (all_slots, booked_slots, available_slots, works_on_day)
            Ctrl->>Ctrl: ok(data=slot_summary)
            Ctrl-->>User: 200 OK (success=true, data=slot_summary)
        end
    end
```

### 5.3 Appointment Booking (`POST /api/appointments`)

Source: [`sequence-appointment-booking.mmd`](diagrams/sequence-appointment-booking.mmd) | [`sequence-appointment-booking.puml`](diagrams/plantuml/sequence-appointment-booking.puml)

```mermaid
sequenceDiagram
    autonumber
    actor User as "Patient / Clinical Staff"
    participant Router as "API Blueprint (router.py)"
    participant Ctrl as "AppointmentController"
    participant ApptSvc as "AppointmentService"
    participant PatSvc as "PatientService"
    participant DocSvc as "DoctorService"
    participant ApptRepo as "SQLiteAppointmentRepository"
    participant DB as "DatabaseManager (SQLite)"

    User->>Router: POST /api/appointments (JSON payload)
    Router->>Ctrl: book_appointment()
    Ctrl->>Ctrl: handle_action(action)
    Ctrl->>Ctrl: get_json_body(required=True) & require_fields(["patient_id", "doctor_id", "appointment_date", "time_slot", "reason"])
    Ctrl->>ApptSvc: book_appointment(payload)

    ApptSvc->>ApptSvc: validate IDs, date (allow_past=False), time_slot (HH:MM), reason, notes
    ApptSvc->>PatSvc: get_patient(patient_id)
    PatSvc-->>ApptSvc: Patient (or raise 404 NotFoundError)

    alt Patient is inactive (not patient.is_active)
        ApptSvc-->>Ctrl: raise InvalidOperationError (400)
        Ctrl-->>User: 400 INVALID_OPERATION
    else Patient is active
        ApptSvc->>DocSvc: get_doctor(doctor_id)
        DocSvc-->>ApptSvc: Doctor (or raise 404 NotFoundError)

        alt Doctor unavailable OR weekday not in available_days OR time_slot not in available_slots
            ApptSvc-->>Ctrl: raise InvalidOperationError (400)
            Ctrl-->>User: 400 INVALID_OPERATION
        else Doctor schedule allows slot
            ApptSvc->>ApptSvc: _ensure_no_booking_conflicts(patient.id, doctor.id, date, time_slot)
            ApptSvc->>ApptRepo: find_active_doctor_slot(doctor_id, date, time_slot)
            ApptRepo->>DB: SELECT ... WHERE doctor_id = ? AND appointment_date = ? AND time_slot = ? AND status IN ('scheduled', 'confirmed')
            DB-->>ApptRepo: row or None
            ApptRepo-->>ApptSvc: existing Appointment or None

            alt Doctor slot already booked (duplicate patient or other patient)
                ApptSvc-->>Ctrl: raise ConflictError (409)
                Ctrl-->>User: 409 CONFLICT_ERROR
            else Doctor slot is free
                ApptSvc->>ApptRepo: find_active_patient_slot(patient_id, date, time_slot)
                ApptRepo->>DB: SELECT ... WHERE patient_id = ? AND appointment_date = ? AND time_slot = ? AND status IN ('scheduled', 'confirmed')
                DB-->>ApptRepo: row or None
                ApptRepo-->>ApptSvc: existing Appointment or None

                alt Patient already booked elsewhere at same date & slot
                    ApptSvc-->>Ctrl: raise ConflictError (409)
                    Ctrl-->>User: 409 CONFLICT_ERROR
                else Conflict-free
                    ApptSvc->>ApptSvc: create Appointment(id=uuid4(), status="scheduled", timestamps=utc_now)
                    ApptSvc->>ApptRepo: save(appointment)
                    ApptRepo->>DB: INSERT INTO appointments (...) & SELECT joined metadata
                    DB-->>ApptRepo: enriched row
                    ApptRepo-->>ApptSvc: Appointment
                    ApptSvc-->>Ctrl: Appointment
                    Ctrl->>Ctrl: created(data=appointment.to_dict())
                    Ctrl-->>User: 201 Created (success=true, data=Appointment)
                end
            end
        end
    end
```

### 5.4 Appointment Cancellation (`DELETE /api/appointments/<id>`)

Source: [`sequence-appointment-cancellation.mmd`](diagrams/sequence-appointment-cancellation.mmd) | [`sequence-appointment-cancellation.puml`](diagrams/plantuml/sequence-appointment-cancellation.puml)

> Note: Cancellation can also be triggered via `PATCH /api/appointments/<id>/status` with `{"status": "cancelled"}`, which enforces `ALLOWED_STATUS_TRANSITIONS` (`scheduled`/`confirmed` -> `cancelled`). Both paths leave the record in the database for auditability and immediately free the slot for new bookings because conflict checks filter strictly by `ACTIVE_BOOKING_STATUSES` (`scheduled`, `confirmed`).

```mermaid
sequenceDiagram
    autonumber
    actor User as "Patient / Clinical Staff"
    participant Router as "API Blueprint (router.py)"
    participant Ctrl as "AppointmentController"
    participant ApptSvc as "AppointmentService"
    participant ApptRepo as "SQLiteAppointmentRepository"
    participant DB as "DatabaseManager (SQLite)"

    User->>Router: DELETE /api/appointments/{appointment_id} (optional JSON body)
    Router->>Ctrl: cancel_appointment(appointment_id)
    Ctrl->>Ctrl: handle_action(action)
    Ctrl->>Ctrl: get_json_body(required=False)
    Ctrl->>ApptSvc: cancel_appointment(appointment_id, cancellation_reason)

    ApptSvc->>ApptSvc: get_appointment(appointment_id)
    ApptSvc->>ApptRepo: get_by_id(cleaned_id)
    ApptRepo->>DB: SELECT a.*, p.name, d.name, d.specialization FROM appointments a LEFT JOIN ... WHERE a.id = ?
    DB-->>ApptRepo: row or None
    ApptRepo-->>ApptSvc: Appointment or None

    alt Appointment not found
        ApptSvc-->>Ctrl: raise NotFoundError (404)
        Ctrl-->>User: 404 NOT_FOUND
    else Appointment exists
        ApptSvc->>ApptSvc: check current_status in CANCELLABLE_STATUSES {"scheduled", "confirmed"}
        alt Current status is terminal ("completed", "cancelled", or "no_show")
            ApptSvc-->>Ctrl: raise InvalidOperationError (400)
            Ctrl-->>User: 400 INVALID_OPERATION
        else Status is "scheduled" or "confirmed"
            ApptSvc->>ApptSvc: validate_optional_str(cancellation_reason, max_length=300)
            ApptSvc->>ApptSvc: status = "cancelled", updated_at = utc_now
            ApptSvc->>ApptRepo: save(appointment)
            ApptRepo->>DB: INSERT INTO appointments (...) ON CONFLICT(id) DO UPDATE SET status='cancelled', cancellation_reason=..., updated_at=...
            DB-->>ApptRepo: committed & joined row fetched
            ApptRepo-->>ApptSvc: updated Appointment
            ApptSvc-->>Ctrl: Appointment
            Ctrl->>Ctrl: ok(data=appointment.to_dict())
            Ctrl-->>User: 200 OK (success=true, data=Appointment)
        end
    end
```

---

## 6. Appointment Lifecycle State Machine

Defined declaratively in [`app/models/appointment.py`](../app/models/appointment.py) (`AppointmentStatus`, `ALLOWED_STATUS_TRANSITIONS`, `CANCELLABLE_STATUSES`):

```mermaid
stateDiagram-v2
    [*] --> scheduled : book_appointment()
    scheduled --> confirmed : update_appointment_status()
    scheduled --> completed : update_appointment_status()
    scheduled --> cancelled : cancel_appointment() / update_appointment_status()
    scheduled --> no_show : update_appointment_status()

    confirmed --> completed : update_appointment_status()
    confirmed --> cancelled : cancel_appointment() / update_appointment_status()
    confirmed --> no_show : update_appointment_status()

    completed --> [*]
    cancelled --> [*]
    no_show --> [*]
```

---

## 7. Key Architectural & Design Decisions

| Design Decision | Implementation Location | Rationale & Trade-Offs |
| :--- | :--- | :--- |
| **Application Factory & Explicit Dependency Injection** | `create_app()` in [`app/__init__.py`](../app/__init__.py) | Avoids global mutable singletons; allows `tests/test_refactoring.py` to inject mock services and run isolated `:memory:` SQLite instances per test. |
| **Protocol-Based Repository Pattern** | `app/repositories/base.py` | Uses Python `typing.Protocol` (`PatientRepository`, `DoctorRepository`, `AppointmentRepository`) so services depend on structural contracts instead of SQLite, enabling future PostgreSQL/mock swaps without altering business logic. |
| **Class-Based Controllers with Template Helper (`BaseController`)** | `app/controllers/` | Eliminates duplicated JSON parsing, required-field validation, and `try/except` boilerplate across controllers while keeping `app/routes/router.py` 100% free of nested `if/elif/else` dispatch logic. |
| **Guard Clauses + Typed `AppError` Hierarchy** | `app/utils/response.py`, `app/services/` | Domain errors raise `ValidationError` (`400`), `InvalidOperationError` (`400`), `NotFoundError` (`404`), or `ConflictError` (`409`) early, translated centrally in `BaseController.handle_action()` and Flask `@app.errorhandler` without leaking stack traces. |
| **Soft-Cancellation & Partial Conflict Indexing** | `app/models/appointment.py`, `app/database/connection.py` | Cancelling an appointment transitions `status` to `"cancelled"` (preserving `cancellation_reason` and history) instead of deleting the row. Composite indexes `(doctor_id, appointment_date, time_slot, status)` and `(patient_id, appointment_date, time_slot, status)` accelerate active conflict queries (`scheduled`/`confirmed`). |
| **Cascade FK + Service-Level Active Appointment Guard** | `SCHEMA_SQL` & `PatientService.delete_patient()` | SQLite defines `ON DELETE CASCADE` for referential cleanup of historical rows, while `PatientService` blocks deletion (`400 InvalidOperationError`) if the patient still has `scheduled` or `confirmed` appointments. |
| **JSON-Serialized Doctor Schedules** | `doctors.available_days`, `doctors.available_slots` | Stores schedule arrays as JSON text in SQLite to avoid extra join tables for MVP simplicity; trade-off is that date-specific schedule overrides would require a separate `doctor_schedules` table in a future iteration. |
| **Conceptual `Admin` Role (No Auth Table)** | Web Dashboard & REST API | Administrative operations (managing doctors, availability, patients, and status transitions) are currently unauthenticated clinical console operations. Modeling `Admin` as a `<<conceptual role>>` accurately reflects the codebase while highlighting where RBAC/authentication can be layered later. |

---

## 8. Cross-View Traceability Matrix

| Domain Concept | Model (`app/models/`) | DB Table (`SCHEMA_SQL`) | Service (`app/services/`) | Controller (`app/controllers/`) | Key Endpoints (`app/routes/router.py`) | Sequence Diagram |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Patient** | `Patient`, `Gender` | `patients` | `PatientService` | `PatientController` | `POST /api/patients`, `GET /api/patients`, `PUT /api/patients/<id>`, `DELETE /api/patients/<id>` | [Patient Registration](diagrams/sequence-patient-registration.mmd) |
| **Doctor** | `Doctor` | `doctors` | `DoctorService`, `AppointmentService` (slots) | `DoctorController` | `POST /api/doctors`, `GET /api/doctors`, `PATCH /api/doctors/<id>/availability`, `GET /api/doctors/<id>/slots` | [Doctor Availability](diagrams/sequence-doctor-availability.mmd) |
| **Appointment** | `Appointment`, `AppointmentStatus` | `appointments` | `AppointmentService` | `AppointmentController` | `POST /api/appointments`, `GET /api/appointments`, `PATCH /api/appointments/<id>/status`, `DELETE /api/appointments/<id>` | [Booking](diagrams/sequence-appointment-booking.mmd), [Cancellation](diagrams/sequence-appointment-cancellation.mmd) |
| **Admin (Role)** | *Conceptual only* | *None* | `PatientService`, `DoctorService`, `AppointmentService` | `PatientController`, `DoctorController`, `AppointmentController` | `GET /api/dashboard/summary`, doctor & status management routes | Reflected across operational endpoints |
