"""Help-desk and after-sales support ticket models (Sprint 4)."""

from __future__ import annotations

import secrets
from typing import Any

from app.models.base_model import BaseModel


class HelpdeskTicketModel(BaseModel):
    """Customer support cases and staff assignments/status."""

    table_name = "helpdesk_tickets"
    allowed_columns = frozenset(
        {
            "ticket_reference",
            "user_id",
            "order_reference",
            "request_type",
            "subject",
            "description",
            "attachment_url",
            "status",
            "assigned_to",
        }
    )

    def generate_reference(self) -> str:
        for _ in range(20):
            ref = f"HLP-{secrets.token_hex(3).upper()}"
            if not self.find_by_field("ticket_reference", ref):
                return ref
        return f"HLP-{secrets.token_hex(4).upper()}"

    def find_by_reference(self, ref: str) -> dict[str, Any] | None:
        sql = (
            "SELECT ht.*, u.full_name AS customer_name, u.email AS customer_email, "
            "su.full_name AS assigned_staff_name "
            "FROM helpdesk_tickets ht "
            "JOIN users u ON u.id = ht.user_id "
            "LEFT JOIN users su ON su.id = ht.assigned_to "
            "WHERE ht.ticket_reference = %s LIMIT 1"
        )
        return self.db.query_one(sql, (ref.strip(),))

    def list_for_user(self, user_id: int) -> list[dict[str, Any]]:
        sql = (
            "SELECT * FROM helpdesk_tickets WHERE user_id = %s "
            "ORDER BY created_at DESC, id DESC"
        )
        return self.db.query_all(sql, (user_id,))

    def list_all_for_staff(self) -> list[dict[str, Any]]:
        sql = (
            "SELECT ht.*, u.full_name AS customer_name, su.full_name AS assigned_staff_name "
            "FROM helpdesk_tickets ht "
            "JOIN users u ON u.id = ht.user_id "
            "LEFT JOIN users su ON su.id = ht.assigned_to "
            "ORDER BY FIELD(ht.status, 'open', 'assigned', 'in_progress', 'resolved', 'closed'), ht.created_at DESC"
        )
        return self.db.query_all(sql)


class HelpdeskMessageModel(BaseModel):
    """Support conversation messages on a helpdesk ticket."""

    table_name = "helpdesk_messages"
    allowed_columns = frozenset({"ticket_id", "sender_id", "sender_role", "message"})

    def list_for_ticket(self, ticket_id: int) -> list[dict[str, Any]]:
        sql = (
            "SELECT hm.*, u.full_name AS sender_name "
            "FROM helpdesk_messages hm "
            "JOIN users u ON u.id = hm.sender_id "
            "WHERE hm.ticket_id = %s "
            "ORDER BY hm.created_at ASC, hm.id ASC"
        )
        return self.db.query_all(sql, (ticket_id,))
