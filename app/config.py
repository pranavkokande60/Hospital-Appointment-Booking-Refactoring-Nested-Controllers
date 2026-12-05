"""Environment-driven application configuration."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _parse_bool(value: str | None, default: bool = False) -> bool:
    """Parse an environment variable string into a boolean."""
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class AppConfig:
    """Strongly typed application settings loaded from environment variables."""

    env: str
    host: str
    port: int
    debug: bool
    testing: bool
    secret_key: str
    database_path: str
    seed_demo_data: bool
    log_level: str
    hospital_name: str

    def to_flask_mapping(self) -> dict[str, object]:
        """Convert configuration fields into a Flask-compatible config dict."""
        return {
            "ENV": self.env,
            "DEBUG": self.debug,
            "TESTING": self.testing,
            "SECRET_KEY": self.secret_key,
            "DATABASE_PATH": self.database_path,
            "SEED_DEMO_DATA": self.seed_demo_data,
            "LOG_LEVEL": self.log_level,
            "HOSPITAL_NAME": self.hospital_name,
        }


def load_config(overrides: dict[str, object] | None = None) -> AppConfig:
    """Load configuration from `.env` and environment variables with optional overrides."""
    load_dotenv(PROJECT_ROOT / ".env", override=False)

    env_name = os.environ.get("FLASK_ENV", "development").strip() or "development"
    testing = _parse_bool(os.environ.get("TESTING"), default=False)
    default_db = ":memory:" if testing else str(PROJECT_ROOT / "data" / "hospital.db")

    raw_db = os.environ.get("DATABASE_PATH", default_db).strip() or default_db
    if raw_db != ":memory:" and not os.path.isabs(raw_db):
        raw_db = str((PROJECT_ROOT / raw_db).resolve())

    port_raw = os.environ.get("FLASK_PORT", "5000")
    try:
        port = int(port_raw)
    except ValueError:
        port = 5000

    config = AppConfig(
        env=env_name,
        host=os.environ.get("FLASK_HOST", "127.0.0.1").strip() or "127.0.0.1",
        port=port,
        debug=_parse_bool(os.environ.get("FLASK_DEBUG"), default=False),
        testing=testing,
        secret_key=os.environ.get("SECRET_KEY", "dev-hospital-booking-secret-key"),
        database_path=raw_db,
        seed_demo_data=_parse_bool(os.environ.get("SEED_DEMO_DATA"), default=not testing),
        log_level=(os.environ.get("LOG_LEVEL", "INFO").strip() or "INFO").upper(),
        hospital_name=os.environ.get("HOSPITAL_NAME", "CarePulse General Hospital").strip()
        or "CarePulse General Hospital",
    )

    if not overrides:
        return config

    return AppConfig(
        env=str(overrides.get("ENV", config.env)),
        host=str(overrides.get("HOST", config.host)),
        port=int(overrides.get("PORT", config.port)),
        debug=bool(overrides.get("DEBUG", config.debug)),
        testing=bool(overrides.get("TESTING", config.testing)),
        secret_key=str(overrides.get("SECRET_KEY", config.secret_key)),
        database_path=str(overrides.get("DATABASE_PATH", config.database_path)),
        seed_demo_data=bool(overrides.get("SEED_DEMO_DATA", config.seed_demo_data)),
        log_level=str(overrides.get("LOG_LEVEL", config.log_level)),
        hospital_name=str(overrides.get("HOSPITAL_NAME", config.hospital_name)),
    )
