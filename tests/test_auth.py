"""Pytest suite for Sprint 1 Authentication stories: US-01, US-02, US-03, US-04."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlparse

from werkzeug.security import generate_password_hash

from app.models.token_model import EmailVerificationTokenModel, PasswordResetTokenModel
from app.models.user_model import RoleModel, UserModel
from app.services.security import generate_token_pair, hash_token
from tests.conftest import extract_csrf, login_via_post


def _extract_token_from_outbox(db, email: str, mail_type: str) -> str:
    row = db.query_one(
        "SELECT action_url FROM email_outbox "
        "WHERE LOWER(recipient_email) = LOWER(%s) AND mail_type = %s "
        "ORDER BY id DESC LIMIT 1",
        (email, mail_type),
    )
    assert row and row.get("action_url")
    url = row["action_url"]
    if "token=" in url:
        return parse_qs(urlparse(url).query)["token"][0]
    return url.rstrip("/").split("/")[-1]


# ---------------- US-01: Customer Registration ----------------

def test_us01_register_valid_customer_creates_hashed_account_and_outbox(client, db):
    get_resp = client.get("/register")
    assert get_resp.status_code == 200
    csrf = extract_csrf(get_resp.data)

    resp = client.post(
        "/register",
        data={
            "csrf_token": csrf,
            "name": "Aasha Tamang",
            "email": "aasha@example.com",
            "phone": "9841234567",
            "password": "Jewel@2026!",
        },
    )
    assert resp.status_code == 201
    assert b"Account created" in resp.data
    assert b"CUS-" in resp.data

    user = UserModel(db).find_by_email("aasha@example.com")
    assert user is not None
    assert user["role_name"] == "customer"
    assert user["password_hash"] != "Jewel@2026!"
    assert user["is_email_verified"] == 0

    raw_token = _extract_token_from_outbox(db, "aasha@example.com", "email_verification")
    token_row = EmailVerificationTokenModel(db).find_by_hash(hash_token(raw_token))
    assert token_row is not None
    # Raw token must never be stored
    assert token_row["token_hash"] != raw_token


def test_us01_register_invalid_inputs_rejected(client):
    csrf = extract_csrf(client.get("/register").data)
    resp = client.post(
        "/register",
        data={
            "csrf_token": csrf,
            "name": "A",
            "email": "not-an-email",
            "phone": "123",
            "password": "weak",
        },
    )
    assert resp.status_code == 400
    assert b"Enter a valid email address" in resp.data


def test_us01_register_duplicate_email_rejected(client):
    csrf = extract_csrf(client.get("/register").data)
    resp = client.post(
        "/register",
        data={
            "csrf_token": csrf,
            "name": "Duplicate User",
            "email": "sumit@jewelnest.local",
            "phone": "9800000009",
            "password": "Jewel@2026!",
        },
    )
    assert resp.status_code == 400
    assert b"already registered" in resp.data


def test_us01_csrf_missing_rejected(client):
    resp = client.post(
        "/register",
        data={
            "name": "No Csrf",
            "email": "nocsrf@example.com",
            "phone": "9800000011",
            "password": "Jewel@2026!",
        },
    )
    assert resp.status_code == 400


# ---------------- US-02: Email Verification ----------------

def test_us02_verify_email_valid_then_reject_reuse(client, db):
    csrf = extract_csrf(client.get("/register").data)
    client.post(
        "/register",
        data={
            "csrf_token": csrf,
            "name": "Nabin Gurung",
            "email": "nabin@example.com",
            "phone": "9812345678",
            "password": "Jewel@2026!",
        },
    )
    raw_token = _extract_token_from_outbox(db, "nabin@example.com", "email_verification")

    ok_resp = client.get(f"/verify-email?token={raw_token}")
    assert ok_resp.status_code == 200
    assert b"Email verified" in ok_resp.data

    user = UserModel(db).find_by_email("nabin@example.com")
    assert user["is_email_verified"] == 1

    # Single-use: second attempt must fail
    reuse_resp = client.get(f"/verify-email?token={raw_token}")
    assert reuse_resp.status_code == 400
    assert b"Link already used" in reuse_resp.data


def test_us02_verify_email_expired_and_invalid_rejected(client, db):
    csrf = extract_csrf(client.get("/register").data)
    client.post(
        "/register",
        data={
            "csrf_token": csrf,
            "name": "Kiran Rai",
            "email": "kiran@example.com",
            "phone": "9812345670",
            "password": "Jewel@2026!",
        },
    )
    raw_token = _extract_token_from_outbox(db, "kiran@example.com", "email_verification")

    # Expire token manually in test DB
    past = (datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=25)).strftime("%Y-%m-%d %H:%M:%S")
    db.execute(
        "UPDATE email_verification_tokens SET expires_at = %s WHERE token_hash = %s",
        (past, hash_token(raw_token)),
    )
    exp_resp = client.get(f"/verify-email?token={raw_token}")
    assert exp_resp.status_code == 400
    assert b"Link expired" in exp_resp.data

    bad_resp = client.get("/verify-email?token=nonexistent-random-token")
    assert bad_resp.status_code == 400
    assert b"Link not valid" in bad_resp.data


def test_us02_unverified_user_login_banner_and_resend(client, db):
    csrf = extract_csrf(client.get("/register").data)
    client.post(
        "/register",
        data={
            "csrf_token": csrf,
            "name": "Unverified Shopper",
            "email": "unverified@example.com",
            "phone": "9812345000",
            "password": "Jewel@2026!",
        },
    )
    acct_resp = login_via_post(client, "unverified@example.com", "Jewel@2026!")
    assert acct_resp.status_code == 200
    assert b"Verify your email" in acct_resp.data
    assert b"Unverified" in acct_resp.data

    resend_csrf = extract_csrf(acct_resp.data)
    resend_resp = client.post(
        "/resend-verification",
        data={"csrf_token": resend_csrf},
        follow_redirects=True,
    )
    assert resend_resp.status_code == 200
    assert b"A new verification link has been sent" in resend_resp.data


# ---------------- US-03: Login, Logout, Lockout & Guest Guard ----------------

def test_us03_login_logout_and_protected_redirect(client):
    # Unauthenticated access redirected to login
    unauth = client.get("/account", follow_redirects=False)
    assert unauth.status_code == 302
    assert "/login" in unauth.headers["Location"]

    # Wrong password shows non-sensitive message
    csrf = extract_csrf(client.get("/login").data)
    bad_login = client.post(
        "/login",
        data={"csrf_token": csrf, "email": "sumit@jewelnest.local", "password": "WrongPassword!1"},
    )
    assert bad_login.status_code == 401
    assert b"Invalid email or password" in bad_login.data

    # Valid login opens account area and sets HttpOnly + SameSite cookie
    csrf_ok = extract_csrf(client.get("/login").data)
    login_raw = client.post(
        "/login",
        data={"csrf_token": csrf_ok, "email": "sumit@jewelnest.local", "password": "Nest@2026!"},
        follow_redirects=False,
    )
    assert login_raw.status_code == 302
    set_cookie = login_raw.headers.get("Set-Cookie", "")
    assert "HttpOnly" in set_cookie
    assert "SameSite=Lax" in set_cookie

    ok_resp = client.get("/account")
    assert ok_resp.status_code == 200
    assert b"Sumit Mandal" in ok_resp.data

    # guest_only blocks logged-in user from /login and /register
    assert client.get("/login", follow_redirects=False).status_code == 302
    assert client.get("/register", follow_redirects=False).status_code == 302

    # Logout clears session
    logout_csrf = extract_csrf(ok_resp.data)
    out_resp = client.post("/logout", data={"csrf_token": logout_csrf}, follow_redirects=False)
    assert out_resp.status_code == 302
    assert "/login" in out_resp.headers["Location"]
    assert client.get("/account", follow_redirects=False).status_code == 302


def test_us03_temporary_lockout_after_five_failures(client):
    for attempt in range(5):
        csrf = extract_csrf(client.get("/login").data)
        resp = client.post(
            "/login",
            data={"csrf_token": csrf, "email": "sumit@jewelnest.local", "password": "BadPassword!1"},
        )
        if attempt < 4:
            assert resp.status_code == 401
        else:
            assert resp.status_code == 429
            assert b"locked" in resp.data.lower()

    # Even correct password is blocked while locked out
    csrf = extract_csrf(client.get("/login").data)
    locked_resp = client.post(
        "/login",
        data={"csrf_token": csrf, "email": "sumit@jewelnest.local", "password": "Nest@2026!"},
    )
    assert locked_resp.status_code == 429


# ---------------- US-04: Password Reset ----------------

def test_us04_forgot_password_neutral_for_unknown_email(client, db):
    csrf = extract_csrf(client.get("/forgot-password").data)
    resp = client.post(
        "/forgot-password",
        data={"csrf_token": csrf, "email": "nobody@unknown.example"},
    )
    assert resp.status_code == 200
    assert b"If nobody@unknown.example matches a JewelNest account" in resp.data
    row = db.query_one(
        "SELECT * FROM email_outbox WHERE recipient_email = %s",
        ("nobody@unknown.example",),
    )
    assert row is None


def test_us04_reset_password_valid_invalidates_other_tokens_and_rejects_reuse(client, db):
    user = UserModel(db).find_by_email("sumit@jewelnest.local")
    # Create an older open token first
    old_raw, old_hash = generate_token_pair()
    PasswordResetTokenModel(db).create(
        {
            "user_id": user["id"],
            "token_hash": old_hash,
            "expires_at": (datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(minutes=30)).strftime("%Y-%m-%d %H:%M:%S"),
        }
    )

    csrf = extract_csrf(client.get("/forgot-password").data)
    resp = client.post(
        "/forgot-password",
        data={"csrf_token": csrf, "email": "sumit@jewelnest.local"},
    )
    assert resp.status_code == 200
    new_raw = _extract_token_from_outbox(db, "sumit@jewelnest.local", "password_reset")

    # Weak password rejected
    reset_get = client.get(f"/reset-password/{new_raw}")
    assert reset_get.status_code == 200
    reset_csrf = extract_csrf(reset_get.data)
    weak_resp = client.post(
        f"/reset-password/{new_raw}",
        data={"csrf_token": reset_csrf, "password": "weak", "confirm_password": "weak"},
    )
    assert weak_resp.status_code == 400

    # Valid reset succeeds
    ok_resp = client.post(
        f"/reset-password/{new_raw}",
        data={
            "csrf_token": reset_csrf,
            "password": "NewStrong@2026!",
            "confirm_password": "NewStrong@2026!",
        },
    )
    assert ok_resp.status_code == 200
    assert b"Password updated" in ok_resp.data

    # Both new_raw and old_raw cannot be used
    assert client.get(f"/reset-password/{new_raw}").status_code == 400
    assert client.get(f"/reset-password/{old_raw}").status_code == 400

    # New password works for login
    login_resp = login_via_post(client, "sumit@jewelnest.local", "NewStrong@2026!")
    assert b"My Profile" in login_resp.data


def test_us04_expired_reset_token_rejected(client, db):
    user = UserModel(db).find_by_email("sumit@jewelnest.local")
    raw_tok, tok_hash = generate_token_pair()
    PasswordResetTokenModel(db).create(
        {
            "user_id": user["id"],
            "token_hash": tok_hash,
            "expires_at": (datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=1)).strftime("%Y-%m-%d %H:%M:%S"),
        }
    )
    resp = client.get(f"/reset-password/{raw_tok}")
    assert resp.status_code == 400
    assert b"expired" in resp.data.lower()
