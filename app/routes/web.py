"""Web UI routes serving the responsive hospital appointment dashboard."""

from __future__ import annotations

from flask import Blueprint, current_app, render_template


def create_web_blueprint() -> Blueprint:
    """Create the frontend web blueprint."""
    web = Blueprint("web", __name__)

    @web.get("/")
    def dashboard() -> str:
        """Render the hospital appointment booking dashboard."""
        return render_template(
            "index.html",
            hospital_name=current_app.config.get(
                "HOSPITAL_NAME", "CarePulse General Hospital"
            ),
        )

    return web
