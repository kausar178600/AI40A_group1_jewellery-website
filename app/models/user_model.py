"""User, role, and login-attempt models."""

from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from app.models.base_model import BaseModel


def _utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class RoleModel(BaseModel):
    """Data access for user roles."""

    table_name = "roles"
    allowed_columns = frozenset({"name", "description"})

    def find_by_name(self, name: str) -> dict[str, Any] | None:
        return self.find_by_field("name", name, many=False)  # type: ignore[return-value]


class UserModel(BaseModel):
    """Data access for customer and staff accounts."""

    table_name = "users"
    allowed_columns = frozenset(
        {
            "customer_code",
            "role_id",
            "full_name",
            "email",
            "phone",
            "date_of_birth",
            "password_hash",
            "is_email_verified",
            "email_verified_at",
            "is_active",
            "locked_until",
        }
    )

    def find_by_email(self, email: str) -> dict[str, Any] | None:
        """Fetch user joined with role name by case-insensitive email."""
        sql = (
            "SELECT u.*, r.name AS role_name "
            "FROM users u "
            "JOIN roles r ON r.id = u.role_id "
            "WHERE LOWER(u.email) = LOWER(%s) LIMIT 1"
        )
        return self.db.query_one(sql, (email.strip(),))

    def find_with_role(self, user_id: int) -> dict[str, Any] | None:
        """Fetch user joined with role name by primary key."""
        sql = (
            "SELECT u.*, r.name AS role_name "
            "FROM users u "
            "JOIN roles r ON r.id = u.role_id "
            "WHERE u.id = %s LIMIT 1"
        )
        return self.db.query_one(sql, (user_id,))

    def generate_unique_customer_code(self, prefix: str = "CUS") -> str:
        """Generate a unique CUS-XXXXXX code."""
        for _ in range(20):
            code = f"{prefix}-{secrets.token_hex(3).upper()}"
            if not self.find_by_field("customer_code", code):
                return code
        return f"{prefix}-{secrets.token_hex(4).upper()}"

    def create_customer(
        self,
        full_name: str,
        email: str,
        phone: str,
        password_hash: str,
        role_id: int,
    ) -> int:
        """Create a new unverified customer account and return its user ID."""
        customer_code = self.generate_unique_customer_code("CUS")
        return self.create(
            {
                "customer_code": customer_code,
                "role_id": role_id,
                "full_name": full_name.strip(),
                "email": email.strip().lower(),
                "phone": phone.strip(),
                "password_hash": password_hash,
                "is_email_verified": 0,
                "is_active": 1,
            }
        )

    def mark_email_verified(self, user_id: int) -> int:
        """Mark a user's email address as verified."""
        return self.update(
            user_id,
            {
                "is_email_verified": 1,
                "email_verified_at": _utc_now().strftime("%Y-%m-%d %H:%M:%S"),
            },
        )

    def update_password(self, user_id: int, password_hash: str) -> int:
        """Update password hash and clear any active login lockout."""
        return self.update(
            user_id,
            {
                "password_hash": password_hash,
                "locked_until": None,
            },
        )

    def lock_until(self, user_id: int, locked_until: datetime) -> int:
        """Set temporary lockout timestamp on a user account."""
        return self.update(
            user_id,
            {"locked_until": locked_until.strftime("%Y-%m-%d %H:%M:%S")},
        )

    def clear_lockout(self, user_id: int) -> int:
        """Clear temporary lockout timestamp."""
        return self.update(user_id, {"locked_until": None})


class LoginAttemptModel(BaseModel):
    """Tracks login attempts for temporary 15-minute lockout after 5 failures."""

    table_name = "login_attempts"
    allowed_columns = frozenset(
        {"email", "ip_address", "user_id", "was_successful", "attempted_at"}
    )

    def record_attempt(
        self,
        email: str,
        ip_address: str,
        was_successful: bool,
        user_id: int | None = None,
    ) -> int:
        return self.create(
            {
                "email": email.strip().lower(),
                "ip_address": ip_address[:64],
                "user_id": user_id,
                "was_successful": 1 if was_successful else 0,
                "attempted_at": _utc_now().strftime("%Y-%m-%d %H:%M:%S"),
            }
        )

    def count_recent_failures(self, email: str, window_minutes: int = 15) -> int:
        """Count failed login attempts since the last successful login within window."""
        cutoff = (_utc_now() - timedelta(minutes=window_minutes)).strftime(
            "%Y-%m-%d %H:%M:%S"
        )
        last_success_row = self.db.query_one(
            "SELECT MAX(attempted_at) AS last_ok FROM login_attempts "
            "WHERE LOWER(email) = LOWER(%s) AND was_successful = 1",
            (email.strip(),),
        )
        effective_since = cutoff
        if last_success_row and last_success_row.get("last_ok"):
            last_ok_str = last_success_row["last_ok"].strftime("%Y-%m-%d %H:%M:%S")
            if last_ok_str > effective_since:
                effective_since = last_ok_str

        row = self.db.query_one(
            "SELECT COUNT(*) AS cnt FROM login_attempts "
            "WHERE LOWER(email) = LOWER(%s) AND was_successful = 0 AND attempted_at > %s",
            (email.strip(), effective_since),
        )
        return int(row["cnt"]) if row else 0
