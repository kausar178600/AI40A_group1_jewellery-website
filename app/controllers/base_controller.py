"""BaseController providing shared template rendering, flashes, JSON, and audit helpers."""

from __future__ import annotations

import secrets
from typing import Any

from flask import current_app, flash, g, jsonify, redirect, render_template, request, session, url_for

from app.models.activity_log_model import ActivityLogModel
from app.models.notification_model import NotificationModel
from app.services.database import Database


class BaseController:
    """Base controller inherited by auth, profile, notifications, and catalogue controllers."""

    @property
    def db(self) -> Database:
        return current_app.extensions["db"]

    @property
    def current_user(self) -> dict[str, Any] | None:
        return getattr(g, "current_user", None)

    def visitor_session_key(self) -> str:
        """Return a stable anonymous session key for guest cart/comparison storage."""
        key = session.get("visitor_key")
        if not key:
            key = secrets.token_hex(16)
            session["visitor_key"] = key
        return key

    def client_ip(self) -> str:
        forwarded = request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
        return (forwarded or request.remote_addr or "127.0.0.1")[:64]

    def render(self, template_name: str, status_code: int = 200, **context: Any) -> Any:
        return render_template(template_name, **context), status_code

    def redirect_to(self, endpoint: str, **values: Any) -> Any:
        return redirect(url_for(endpoint, **values))

    def flash_success(self, message: str) -> None:
        flash(message, "success")

    def flash_info(self, message: str) -> None:
        flash(message, "info")

    def flash_warning(self, message: str) -> None:
        flash(message, "warning")

    def flash_error(self, message: str) -> None:
        flash(message, "error")

    def json_success(self, data: dict[str, Any] | None = None, status: int = 200) -> Any:
        payload = {"ok": True}
        if data:
            payload.update(data)
        return jsonify(payload), status

    def json_error(
        self,
        message: str,
        status: int = 400,
        errors: dict[str, str] | None = None,
    ) -> Any:
        payload: dict[str, Any] = {"ok": False, "message": message}
        if errors:
            payload["errors"] = errors
        return jsonify(payload), status

    def notify_user(self, user_id: int, event_type: str, title: str, message: str) -> int:
        """Create a customer-owned notification entry."""
        return NotificationModel(self.db).create_notification(
            user_id=user_id,
            event_type=event_type,
            title=title,
            message=message,
        )

    def log_activity(
        self,
        action: str,
        details: str,
        user_id: int | None = None,
        actor_role: str | None = None,
        entity_type: str = "",
        entity_id: int | None = None,
    ) -> int:
        """Record an audit/activity event in activity_log."""
        uid = user_id if user_id is not None else (self.current_user["id"] if self.current_user else None)
        role = actor_role or (self.current_user["role_name"] if self.current_user else "guest")
        return ActivityLogModel(self.db).record(
            action=action,
            details=details,
            user_id=uid,
            actor_role=role,
            entity_type=entity_type,
            entity_id=entity_id,
            ip_address=self.client_ip(),
        )
