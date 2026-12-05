"""Routing blueprint factories."""

from app.routes.router import create_api_blueprint
from app.routes.web import create_web_blueprint

__all__ = ["create_api_blueprint", "create_web_blueprint"]
