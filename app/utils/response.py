"""Shared response builders and application exception hierarchy."""

from __future__ import annotations

from typing import Any

from flask import Response, jsonify


class AppError(Exception):
    """Base exception for all expected application and domain errors."""

    status_code: int = 400
    error_code: str = "APP_ERROR"

    def __init__(
        self,
        message: str,
        status_code: int | None = None,
        error_code: str | None = None,
        details: Any = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code
        if error_code is not None:
            self.error_code = error_code
        self.details = details


class ValidationError(AppError):
    """Raised when request payload or domain input fails validation."""

    status_code = 400
    error_code = "VALIDATION_ERROR"


class NotFoundError(AppError):
    """Raised when a requested entity cannot be located."""

    status_code = 404
    error_code = "NOT_FOUND"


class ConflictError(AppError):
    """Raised when an operation conflicts with existing resource state or schedule."""

    status_code = 409
    error_code = "CONFLICT_ERROR"


class InvalidOperationError(AppError):
    """Raised when a domain state transition or operation is not allowed."""

    status_code = 400
    error_code = "INVALID_OPERATION"


def success_response(
    data: Any = None,
    message: str = "Success",
    status_code: int = 200,
) -> tuple[Response, int]:
    """Build a standardized JSON success response."""
    payload: dict[str, Any] = {
        "success": True,
        "message": message,
        "data": data,
    }
    return jsonify(payload), status_code


def error_response(
    message: str,
    status_code: int = 400,
    error_code: str = "BAD_REQUEST",
    details: Any = None,
) -> tuple[Response, int]:
    """Build a standardized JSON error response without leaking internals."""
    error_body: dict[str, Any] = {
        "code": error_code,
        "message": message,
    }
    if details is not None:
        error_body["details"] = details

    payload: dict[str, Any] = {
        "success": False,
        "error": error_body,
    }
    return jsonify(payload), status_code
