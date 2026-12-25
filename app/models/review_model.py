"""Customer product review & moderation model (Sprint 4)."""

from __future__ import annotations

from typing import Any

from app.models.base_model import BaseModel


class ReviewModel(BaseModel):
    """Verified-purchase product reviews with duplicate prevention and moderation."""

    table_name = "reviews"
    allowed_columns = frozenset(
        {
            "user_id",
            "product_id",
            "order_item_id",
            "rating",
            "comment",
            "moderation_status",
            "moderated_by",
        }
    )

    def list_approved_for_product(self, product_id: int) -> list[dict[str, Any]]:
        sql = (
            "SELECT r.*, u.full_name AS author_name "
            "FROM reviews r "
            "JOIN users u ON u.id = r.user_id "
            "WHERE r.product_id = %s AND r.moderation_status = 'approved' "
            "ORDER BY r.created_at DESC, r.id DESC"
        )
        return self.db.query_all(sql, (product_id,))

    def list_eligible_purchases(self, user_id: int) -> list[dict[str, Any]]:
        """Return delivered/confirmed order items belonging to user_id and any existing review."""
        sql = (
            "SELECT oi.id AS order_item_id, oi.product_id, oi.product_name, oi.sku, "
            "o.order_reference, o.status AS order_status, "
            "r.id AS review_id, r.rating, r.comment, r.moderation_status "
            "FROM order_items oi "
            "JOIN orders o ON o.id = oi.order_id "
            "LEFT JOIN reviews r ON r.order_item_id = oi.id AND r.user_id = %s "
            "WHERE o.user_id = %s AND o.status IN ('delivered', 'confirmed', 'ready', 'dispatched') "
            "ORDER BY o.created_at DESC, oi.id ASC"
        )
        return self.db.query_all(sql, (user_id, user_id))

    def find_by_user_order_item(self, user_id: int, order_item_id: int) -> dict[str, Any] | None:
        sql = "SELECT * FROM reviews WHERE user_id = %s AND order_item_id = %s LIMIT 1"
        return self.db.query_one(sql, (user_id, order_item_id))

    def list_all_for_moderation(self) -> list[dict[str, Any]]:
        sql = (
            "SELECT r.*, u.full_name AS author_name, p.name AS product_name, p.slug AS product_slug "
            "FROM reviews r "
            "JOIN users u ON u.id = r.user_id "
            "JOIN products p ON p.id = r.product_id "
            "ORDER BY FIELD(r.moderation_status, 'pending', 'approved', 'rejected'), r.created_at DESC"
        )
        return self.db.query_all(sql)
