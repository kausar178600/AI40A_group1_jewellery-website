"""Single-use verification and password reset token models (hash-only storage)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from app.models.base_model import BaseModel


def _utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class _BaseTokenModel(BaseModel):
    """Shared single-use hashed token logic for email verification and password reset."""

    allowed_columns = frozenset({"user_id", "token_hash", "expires_at", "used_at"})

    def issue_token(self, user_id: int, token_hash: str, expires_at: datetime) -> int:
        """Invalidate older unused tokens for this user and store the new token hash."""
        self.invalidate_open_tokens(user_id)
        return self.create(
            {
                "user_id": user_id,
                "token_hash": token_hash,
                "expires_at": expires_at.strftime("%Y-%m-%d %H:%M:%S"),
                "used_at": None,
            }
        )

    def invalidate_open_tokens(self, user_id: int) -> int:
        """Mark all unused tokens for a user as used/invalidated."""
        now_str = _utc_now().strftime("%Y-%m-%d %H:%M:%S")
        sql = f"UPDATE `{self.table_name}` SET used_at = %s WHERE user_id = %s AND used_at IS NULL"
        return self.db.execute(sql, (now_str, user_id))

    def find_by_hash(self, token_hash: str) -> dict[str, Any] | None:
        return self.find_by_field("token_hash", token_hash, many=False)  # type: ignore[return-value]

    def mark_used(self, token_id: int) -> int:
        now_str = _utc_now().strftime("%Y-%m-%d %H:%M:%S")
        return self.update(token_id, {"used_at": now_str})

    def evaluate_token(self, token_hash: str) -> tuple[str, dict[str, Any] | None]:
        """Return status ('valid', 'invalid', 'used', 'expired') and token row."""
        row = self.find_by_hash(token_hash)
        if not row:
            return "invalid", None
        if row.get("used_at") is not None:
            return "used", row
        expires_at = row.get("expires_at")
        if isinstance(expires_at, str):
            expires_at = datetime.strptime(expires_at, "%Y-%m-%d %H:%M:%S")
        if expires_at <= _utc_now():
            return "expired", row
        return "valid", row


class EmailVerificationTokenModel(_BaseTokenModel):
    """Email verification tokens (24-hour TTL, single-use)."""

    table_name = "email_verification_tokens"

    def issue_for_user(self, user_id: int, token_hash: str, ttl_hours: int = 24) -> int:
        return self.issue_token(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=_utc_now() + timedelta(hours=ttl_hours),
        )


class PasswordResetTokenModel(_BaseTokenModel):
    """Password reset tokens (30-minute TTL, single-use)."""

    table_name = "password_reset_tokens"

    def issue_for_user(self, user_id: int, token_hash: str, ttl_minutes: int = 30) -> int:
        return self.issue_token(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=_utc_now() + timedelta(minutes=ttl_minutes),
        )
