"""Security helpers: validation, token hashing, password rules, and route decorators."""

from __future__ import annotations

import hashlib
import re
import secrets
from functools import wraps
from typing import Any, Callable

from flask import abort, current_app, flash, g, redirect, request, session, url_for

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$")
NAME_RE = re.compile(r"^[A-Za-z][A-Za-z\s.'-]{1,119}$")
PHONE_STRIP_RE = re.compile(r"[\s\-()]+")
PHONE_DIGITS_RE = re.compile(r"^\+?\d{7,15}$")


def normalize_email(email: str) -> str:
    """Trim and lowercase an email address."""
    return (email or "").strip().lower()


def clean_phone(phone: str) -> str:
    """Strip spaces, hyphens, and parentheses from a phone string."""
    return PHONE_STRIP_RE.sub("", (phone or "").strip())


def validate_name(name: str, field_label: str = "Full name") -> str | None:
    """Validate a human name; return error message or None."""
    cleaned = (name or "").strip()
    if not cleaned:
        return f"Enter your {field_label.lower()}."
    if len(cleaned) < 2 or len(cleaned) > 120:
        return f"{field_label} must be between 2 and 120 characters."
    if not NAME_RE.match(cleaned):
        return f"{field_label} may contain letters, spaces, periods, hyphens, and apostrophes only."
    return None


def validate_email(email: str) -> str | None:
    """Validate email format; return error message or None."""
    cleaned = normalize_email(email)
    if not cleaned:
        return "Enter your email address."
    if len(cleaned) > 191 or not EMAIL_RE.match(cleaned):
        return "Enter a valid email address, such as name@example.com."
    return None


def validate_phone(phone: str) -> str | None:
    """Validate phone format (7 to 15 digits, optional leading +)."""
    cleaned = clean_phone(phone)
    if not cleaned:
        return "Enter your phone number."
    if not PHONE_DIGITS_RE.match(cleaned):
        return "Enter a valid phone number with 7 to 15 digits."
    return None


def validate_password_strength(password: str) -> list[str]:
    """Check password complexity rules (min 8, upper, lower, digit, symbol)."""
    errors: list[str] = []
    if not password:
        return ["Password is required."]
    if len(password) < 8:
        errors.append("Password must be at least 8 characters long.")
    if not re.search(r"[A-Z]", password):
        errors.append("Password must include at least one uppercase letter.")
    if not re.search(r"[a-z]", password):
        errors.append("Password must include at least one lowercase letter.")
    if not re.search(r"[0-9]", password):
        errors.append("Password must include at least one number.")
    if not re.search(r"[^A-Za-z0-9]", password):
        errors.append("Password must include at least one special symbol (e.g. !@#$%).")
    return errors


def generate_token_pair() -> tuple[str, str]:
    """Generate a cryptographically random raw token and its SHA-256 hex digest."""
    raw_token = secrets.token_urlsafe(32)
    return raw_token, hash_token(raw_token)


def hash_token(raw_token: str) -> str:
    """Hash a raw token with SHA-256 before storing or querying in MySQL."""
    return hashlib.sha256((raw_token or "").encode("utf-8")).hexdigest()


def login_required(view_func: Callable[..., Any]) -> Callable[..., Any]:
    """Redirect unauthenticated visitors to the login page."""

    @wraps(view_func)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        if not getattr(g, "current_user", None):
            flash("Please log in to access your account.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return view_func(*args, **kwargs)

    return wrapped


def guest_only(view_func: Callable[..., Any]) -> Callable[..., Any]:
    """Prevent already authenticated users from opening guest-only auth pages."""

    @wraps(view_func)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        if getattr(g, "current_user", None):
            flash("You are already logged in.", "info")
            return redirect(url_for("profile.account"))
        return view_func(*args, **kwargs)

    return wrapped


def role_required(*allowed_roles: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Require authentication and membership in one of allowed_roles (403 otherwise)."""

    normalized = {r.strip().lower() for r in allowed_roles}

    def decorator(view_func: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(view_func)
        def wrapped(*args: Any, **kwargs: Any) -> Any:
            user = getattr(g, "current_user", None)
            if not user:
                flash("Please log in to continue.", "warning")
                return redirect(url_for("auth.login", next=request.path))
            user_role = (user.get("role_name") or "").strip().lower()
            if user_role not in normalized:
                current_app.logger.warning(
                    "Access denied (403) for user_id=%s role=%s on %s",
                    user.get("id"),
                    user_role,
                    request.path,
                )
                abort(403)
            return view_func(*args, **kwargs)

        return wrapped

    return decorator


def clear_auth_session() -> None:
    """Clear all authenticated user keys from the Flask session."""
    session.pop("user_id", None)
    session.pop("role_name", None)
    session.clear()
