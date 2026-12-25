"""Delivery and showroom collection tracking model (Sprint 4)."""

from __future__ import annotations

from typing import Any

from app.models.base_model import BaseModel


class DeliveryTrackingModel(BaseModel):
    """Tracks dispatch, in-transit, ready-for-collection, and delivered status per order."""

    table_name = "delivery_tracking"
    allowed_columns = frozenset(
        {
            "order_id",
            "fulfilment_mode",
            "status",
            "tracking_reference",
            "collection_instructions",
            "updated_by",
            "status_timestamp",
        }
    )

    def find_by_order(self, order_id: int) -> dict[str, Any] | None:
        sql = (
            "SELECT dt.*, u.full_name AS updated_by_name "
            "FROM delivery_tracking dt "
            "LEFT JOIN users u ON u.id = dt.updated_by "
            "WHERE dt.order_id = %s LIMIT 1"
        )
        return self.db.query_one(sql, (order_id,))

    def list_for_user(self, user_id: int) -> list[dict[str, Any]]:
        sql = (
            "SELECT dt.*, o.order_reference, o.status AS order_status, o.total_indicative_npr "
            "FROM orders o "
            "LEFT JOIN delivery_tracking dt ON dt.order_id = o.id "
            "WHERE o.user_id = %s "
            "ORDER BY o.created_at DESC, o.id DESC"
        )
        return self.db.query_all(sql, (user_id,))

    def list_all_for_staff(self) -> list[dict[str, Any]]:
        sql = (
            "SELECT dt.*, o.order_reference, o.status AS order_status, u.full_name AS customer_name "
            "FROM orders o "
            "JOIN users u ON u.id = o.user_id "
            "LEFT JOIN delivery_tracking dt ON dt.order_id = o.id "
            "ORDER BY o.created_at DESC, o.id DESC"
        )
        return self.db.query_all(sql)
