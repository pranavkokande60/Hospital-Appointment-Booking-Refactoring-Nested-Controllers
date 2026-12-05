"""Class-based HTTP controllers."""

from app.controllers.appointment_controller import AppointmentController
from app.controllers.base_controller import BaseController
from app.controllers.doctor_controller import DoctorController
from app.controllers.patient_controller import PatientController

__all__ = [
    "AppointmentController",
    "BaseController",
    "DoctorController",
    "PatientController",
]
