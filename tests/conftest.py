"""Pytest fixtures for JewelNest using an isolated MySQL test database (jewelnest_test)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from app import create_app

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SEED_PATH = PROJECT_ROOT / "database" / "seed.sql"

_CSRF_RE = re.compile(r'name="csrf_token"[^>]*value="([^"]+)"')


def extract_csrf(html_bytes: bytes) -> str:
    """Extract the Flask-WTF CSRF hidden input token from an HTML response."""
    text = html_bytes.decode("utf-8", errors="ignore")
    match = _CSRF_RE.search(text)
    assert match, "Expected csrf_token hidden input in HTML response"
    return match.group(1)


@pytest.fixture(scope="session")
def app():
    """Create Flask app configured for TestingConfig with fresh jewelnest_test schema + seed."""
    flask_app = create_app("testing", init_db=True)
    db = flask_app.extensions["db"]
    db.run_sql_file(SEED_PATH)
    yield flask_app


@pytest.fixture(autouse=True)
def reset_db_between_tests(app):
    """Ensure deterministic seed state before each test."""
    db = app.extensions["db"]
    db.run_sql_file(SEED_PATH)
    yield


@pytest.fixture()
def client(app):
    """Fresh Flask test client per test."""
    return app.test_client()


@pytest.fixture()
def db(app):
    """Direct Database helper pointing to jewelnest_test."""
    return app.extensions["db"]


def login_via_post(client, email: str, password: str):
    """Fetch /login CSRF token and submit login credentials."""
    resp = client.get("/login")
    token = extract_csrf(resp.data)
    return client.post(
        "/login",
        data={"csrf_token": token, "email": email, "password": password},
        follow_redirects=True,
    )
