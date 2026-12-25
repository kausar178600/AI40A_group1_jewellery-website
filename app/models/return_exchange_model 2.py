"""Return and exchange request model (Sprint 4)."""

from __future__ import annotations

import secrets
from typing import Any

from app.models.base_model import BaseModel


class ReturnExchangeModel(BaseModel):
    """Customer post-purchase return and exchange requests and staff decisions."""

    table_name = "return_exchange_requests"
    allowed_columns = frozenset(
        {
            "request_reference",
            "user_id",
            "order_id",
            "order_item_id",
            "request_type",
            "reason",
            "supporting_details",
            "status",
            "decision_reason",
            "reviewed_by",
            "reviewed_at",
        }
    )

    def generate_reference(self) -> str:
        for _ in range(20):
            ref = f"RET-{secrets.token_hex(3).upper()}"
            if not self.find_by_field("request_reference", ref):
                return ref
        return f"RET-{secrets.token_hex(4).upper()}"

    def find_by_reference(self, ref: str) -> dict[str, Any] | None:
        sql = (
            "SELECT rer.*, o.order_reference, oi.product_name, oi.sku, u.full_name AS customer_name "
            "FROM return_exchange_requests rer "
            "JOIN orders o ON o.id = rer.order_id "
            "JOIN order_items oi ON oi.id = rer.order_item_id "
            "JOIN users u ON u.id = rer.user_id "
            "WHERE rer.request_reference = %s LIMIT 1"
        )
        return self.db.query_one(sql, (ref.strip(),))

    def list_for_user(self, user_id: int) -> list[dict[str, Any]]:
        sql = (
            "SELECT rer.*, o.order_reference, oi.product_name, oi.sku "
            "FROM return_exchange_requests rer "
            "JOIN orders o ON o.id = rer.order_id "
            "JOIN order_items oi ON oi.id = rer.order_item_id "
            "WHERE rer.user_id = %s "
            "ORDER BY rer.created_at DESC, rer.id DESC"
        )
        return self.db.query_all(sql, (user_id,))

    def list_all_for_staff(self) -> list[dict[str, Any]]:
        sql = (
            "SELECT rer.*, o.order_reference, oi.product_name, oi.sku, u.full_name AS customer_name "
            "FROM return_exchange_requests rer "
            "JOIN orders o ON o.id = rer.order_id "
            "JOIN order_items oi ON oi.id = rer.order_item_id "
            "JOIN users u ON u.id = rer.user_id "
            "ORDER BY FIELD(rer.status, 'pending', 'approved', 'rejected'), rer.created_at DESC"
        )
        return self.db.query_all(sql)

    def list_eligible_order_items(self, user_id: int) -> list[dict[str, Any]]:
        """Return items from customer's delivered or ready orders."""
        sql = (
            "SELECT oi.id AS order_item_id, oi.product_name, oi.sku, oi.quantity, "
            "o.id AS order_id, o.order_reference, o.status AS order_status "
            "FROM order_items oi "
            "JOIN orders o ON o.id = oi.order_id "
            "WHERE o.user_id = %s AND o.status IN ('delivered', 'dispatched', 'ready') "
            "ORDER BY o.created_at DESC, oi.id ASC"
        )
        return self.db.query_all(sql, (user_id,))
