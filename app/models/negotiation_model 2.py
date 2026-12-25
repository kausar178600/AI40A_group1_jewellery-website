"""Price negotiation and customer-staff chat models (Sprint 3)."""

from __future__ import annotations

from typing import Any

from app.models.base_model import BaseModel


class NegotiationModel(BaseModel):
    """Enquiry and price negotiation threads linked to a product or order."""

    table_name = "negotiations"
    allowed_columns = frozenset(
        {
            "user_id",
            "product_id",
            "order_id",
            "subject",
            "proposed_price_npr",
            "offer_status",
            "assigned_staff_id",
        }
    )

    def find_detail(self, negotiation_id: int) -> dict[str, Any] | None:
        sql = (
            "SELECT n.*, u.full_name AS customer_name, u.email AS customer_email, "
            "p.name AS product_name, p.slug AS product_slug, p.indicative_price_npr, "
            "o.order_reference "
            "FROM negotiations n "
            "JOIN users u ON u.id = n.user_id "
            "LEFT JOIN products p ON p.id = n.product_id "
            "LEFT JOIN orders o ON o.id = n.order_id "
            "WHERE n.id = %s LIMIT 1"
        )
        return self.db.query_one(sql, (negotiation_id,))

    def list_for_user(self, user_id: int) -> list[dict[str, Any]]:
        sql = (
            "SELECT n.*, p.name AS product_name, o.order_reference "
            "FROM negotiations n "
            "LEFT JOIN products p ON p.id = n.product_id "
            "LEFT JOIN orders o ON o.id = n.order_id "
            "WHERE n.user_id = %s "
            "ORDER BY n.updated_at DESC, n.id DESC"
        )
        return self.db.query_all(sql, (user_id,))

    def list_all_for_staff(self) -> list[dict[str, Any]]:
        sql = (
            "SELECT n.*, u.full_name AS customer_name, p.name AS product_name, o.order_reference "
            "FROM negotiations n "
            "JOIN users u ON u.id = n.user_id "
            "LEFT JOIN products p ON p.id = n.product_id "
            "LEFT JOIN orders o ON o.id = n.order_id "
            "ORDER BY FIELD(n.offer_status, 'open', 'countered', 'accepted', 'declined'), n.updated_at DESC"
        )
        return self.db.query_all(sql)


class NegotiationMessageModel(BaseModel):
    """Individual messages and proposed prices within a negotiation conversation."""

    table_name = "negotiation_messages"
    allowed_columns = frozenset(
        {"negotiation_id", "sender_id", "sender_role", "message", "proposed_price_npr"}
    )

    def list_for_thread(self, negotiation_id: int) -> list[dict[str, Any]]:
        sql = (
            "SELECT nm.*, u.full_name AS sender_name "
            "FROM negotiation_messages nm "
            "JOIN users u ON u.id = nm.sender_id "
            "WHERE nm.negotiation_id = %s "
            "ORDER BY nm.created_at ASC, nm.id ASC"
        )
        return self.db.query_all(sql, (negotiation_id,))
