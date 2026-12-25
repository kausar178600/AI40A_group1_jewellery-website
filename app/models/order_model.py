"""Order request & order item models (Sprint 3)."""

from __future__ import annotations

import secrets
from typing import Any

from app.models.base_model import BaseModel


class OrderModel(BaseModel):
    """Customer order requests and staff price/status confirmation."""

    table_name = "orders"
    allowed_columns = frozenset(
        {
            "order_reference",
            "user_id",
            "address_id",
            "status",
            "total_indicative_npr",
            "confirmed_price_npr",
            "customer_notes",
            "staff_notes",
            "confirmed_by",
        }
    )

    def generate_reference(self) -> str:
        for _ in range(20):
            ref = f"ORD-{secrets.token_hex(3).upper()}"
            if not self.find_by_field("order_reference", ref):
                return ref
        return f"ORD-{secrets.token_hex(4).upper()}"

    def find_by_reference(self, order_reference: str) -> dict[str, Any] | None:
        sql = (
            "SELECT o.*, u.full_name AS customer_name, u.email AS customer_email, u.phone AS customer_phone, "
            "a.address_type, a.receiver_name, a.street, a.city, a.province, a.phone AS address_phone, "
            "cu.full_name AS confirmed_by_name "
            "FROM orders o "
            "JOIN users u ON u.id = o.user_id "
            "LEFT JOIN addresses a ON a.id = o.address_id "
            "LEFT JOIN users cu ON cu.id = o.confirmed_by "
            "WHERE o.order_reference = %s LIMIT 1"
        )
        return self.db.query_one(sql, (order_reference.strip(),))

    def list_for_user(self, user_id: int) -> list[dict[str, Any]]:
        sql = (
            "SELECT o.*, COUNT(oi.id) AS item_count "
            "FROM orders o "
            "LEFT JOIN order_items oi ON oi.order_id = o.id "
            "WHERE o.user_id = %s "
            "GROUP BY o.id "
            "ORDER BY o.created_at DESC, o.id DESC"
        )
        return self.db.query_all(sql, (user_id,))

    def list_all_for_staff(self, status_filter: str = "all") -> list[dict[str, Any]]:
        sql = (
            "SELECT o.*, u.full_name AS customer_name, u.email AS customer_email, COUNT(oi.id) AS item_count "
            "FROM orders o "
            "JOIN users u ON u.id = o.user_id "
            "LEFT JOIN order_items oi ON oi.order_id = o.id "
        )
        params: list[Any] = []
        if status_filter != "all":
            sql += "WHERE o.status = %s "
            params.append(status_filter)
        sql += "GROUP BY o.id ORDER BY o.created_at DESC, o.id DESC"
        return self.db.query_all(sql, params)


class OrderItemModel(BaseModel):
    """Line items within an order request."""

    table_name = "order_items"
    allowed_columns = frozenset(
        {
            "order_id",
            "product_id",
            "product_name",
            "sku",
            "quantity",
            "unit_indicative_npr",
            "line_total_npr",
        }
    )

    def list_for_order(self, order_id: int) -> list[dict[str, Any]]:
        sql = (
            "SELECT oi.*, p.slug, p.material, p.purity_label "
            "FROM order_items oi "
            "JOIN products p ON p.id = oi.product_id "
            "WHERE oi.order_id = %s ORDER BY oi.id ASC"
        )
        return self.db.query_all(sql, (order_id,))

    def find_owned_item(self, order_item_id: int, user_id: int) -> dict[str, Any] | None:
        sql = (
            "SELECT oi.*, o.user_id, o.status AS order_status, o.order_reference "
            "FROM order_items oi "
            "JOIN orders o ON o.id = oi.order_id "
            "WHERE oi.id = %s AND o.user_id = %s LIMIT 1"
        )
        return self.db.query_one(sql, (order_item_id, user_id))
