"""Single-command entry point for the Hospital Appointment Booking System."""

from __future__ import annotations

from app import create_app
from app.config import load_config

config = load_config()
app = create_app()

if __name__ == "__main__":
    print(
        f"Starting {config.hospital_name} on http://{config.host}:{config.port} "
        f"(env={config.env})"
    )
    app.run(host=config.host, port=config.port, debug=config.debug)
