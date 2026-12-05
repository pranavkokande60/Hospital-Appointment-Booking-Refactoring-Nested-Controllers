"""Reusable base controller providing common request, validation, and response helpers."""

from __future__ import annotations

from collections.abc import Callable, Sequence
import logging
from typing import Any

from flask import Response, request

from app.utils.response import AppError, ValidationError, error_response, success_response


class BaseController:
    """Base class for HTTP controllers handling common request/response concerns."""

    def __init__(self) -> None:
        self._logger = logging.getLogger(self.__class__.__name__)

    def get_json_body(self, required: bool = True) -> dict[str, Any]:
        """Parse and validate that the request body is a JSON object."""
        payload = request.get_json(silent=True)
        if payload is None:
            if required:
                raise ValidationError("Request body must be a valid JSON object.")
            return {}
        if not isinstance(payload, dict):
            raise ValidationError("Request body must be a valid JSON object.")
        return payload

    def require_fields(self, data: dict[str, Any], fields: Sequence[str]) -> None:
        """Ensure all required top-level keys are present in the request payload."""
        missing = [field for field in fields if field not in data or data[field] is None]
        if missing:
            raise ValidationError(
                f"Missing required field(s): {', '.join(missing)}.",
                details={"missing_fields": missing},
            )

    def get_query_param(self, name: str) -> str | None:
        """Retrieve a trimmed optional query parameter."""
        value = request.args.get(name)
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None

    def ok(self, data: Any = None, message: str = "Success") -> tuple[Response, int]:
        """Return a 200 OK JSON response."""
        return success_response(data=data, message=message, status_code=200)

    def created(self, data: Any = None, message: str = "Created") -> tuple[Response, int]:
        """Return a 201 Created JSON response."""
        return success_response(data=data, message=message, status_code=201)

    def handle_action(
        self,
        action: Callable[[], tuple[Response, int]],
    ) -> tuple[Response, int]:
        """Execute a controller action with centralized error handling."""
        try:
            return action()
        except AppError as exc:
            self._logger.warning("Application error [%s]: %s", exc.error_code, exc.message)
            return error_response(
                message=exc.message,
                status_code=exc.status_code,
                error_code=exc.error_code,
                details=exc.details,
            )
        except Exception:
            self._logger.exception("Unhandled error while processing controller action.")
            return error_response(
                message="An unexpected internal server error occurred.",
                status_code=500,
                error_code="INTERNAL_SERVER_ERROR",
            )
