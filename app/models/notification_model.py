"""Notification and email outbox models (US-02, US-04, US-24)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.models.base_model import BaseModel


class NotificationModel(BaseModel):
    """Customer-scoped notifications for account & profile events."""

    table_name = "notifications"
    allowed_columns = frozenset(
        {"user_id", "event_type", "title", "message", "is_read", "read_at"}
    )

    def create_notification(
        self, user_id: int, event_type: str, title: str, message: str
    ) -> int:
        return self.create(
            {
                "user_id": user_id,
                "event_type": event_type,
                "title": title,
                "message": message,
                "is_read": 0,
            }
        )

    def list_for_user(
        self, user_id: int, filter_status: str = "all"
    ) -> list[dict[str, Any]]:
        """List notifications belonging exclusively to user_id."""
        sql = "SELECT * FROM notifications WHERE user_id = %s"
        params: list[Any] = [user_id]
        if filter_status == "unread":
            sql += " AND is_read = 0"
        elif filter_status == "read":
            sql += " AND is_read = 1"
        sql += " ORDER BY is_read ASC, created_at DESC, id DESC"
        return self.db.query_all(sql, params)

    def count_unread(self, user_id: int) -> int:
        row = self.db.query_one(
            "SELECT COUNT(*) AS cnt FROM notifications WHERE user_id = %s AND is_read = 0",
            (user_id,),
        )
        return int(row["cnt"]) if row else 0

    def mark_read_owned(self, notification_id: int, user_id: int) -> bool:
        """Mark a single notification read only if it belongs to user_id."""
        now_str = datetime.now(timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%d %H:%M:%S")
        sql = (
            "UPDATE notifications SET is_read = 1, read_at = %s "
            "WHERE id = %s AND user_id = %s"
        )
        affected = self.db.execute(sql, (now_str, notification_id, user_id))
        return affected > 0

    def mark_all_read(self, user_id: int) -> int:
        now_str = datetime.now(timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%d %H:%M:%S")
        sql = (
            "UPDATE notifications SET is_read = 1, read_at = %s "
            "WHERE user_id = %s AND is_read = 0"
        )
        return self.db.execute(sql, (now_str, user_id))


class EmailOutboxModel(BaseModel):
    """Stores outgoing development/transactional emails in email_outbox."""

    table_name = "email_outbox"
    allowed_columns = frozenset(
        {"recipient_email", "subject", "body_text", "action_url", "mail_type", "status"}
    )

    def list_recent_for_email(self, email: str, limit: int = 10) -> list[dict[str, Any]]:
        sql = (
            "SELECT * FROM email_outbox WHERE LOWER(recipient_email) = LOWER(%s) "
            "ORDER BY created_at DESC, id DESC LIMIT %s"
        )
        return self.db.query_all(sql, (email.strip(), int(limit)))
