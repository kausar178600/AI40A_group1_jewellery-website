"""Wishlist model (Sprint 3)."""

from __future__ import annotations

from typing import Any

from app.models.base_model import BaseModel


class WishlistModel(BaseModel):
    """Customer-scoped saved wishlist items."""

    table_name = "wishlists"
    allowed_columns = frozenset({"user_id", "product_id"})

    def list_for_user(self, user_id: int) -> list[dict[str, Any]]:
        sql = (
            "SELECT w.id AS wishlist_id, w.created_at AS saved_at, "
            "p.id, p.sku, p.slug, p.name, p.material, p.purity_label, "
            "p.indicative_price_npr, p.stock_quantity, p.availability_status, p.is_active, "
            "c.name AS category_name, pi.image_url AS primary_image_url "
            "FROM wishlists w "
            "JOIN products p ON p.id = w.product_id "
            "JOIN categories c ON c.id = p.primary_category_id "
            "LEFT JOIN product_images pi ON pi.product_id = p.id AND pi.is_primary = 1 AND pi.view_type = 'gallery' "
            "WHERE w.user_id = %s "
            "ORDER BY w.created_at DESC, w.id DESC"
        )
        return self.db.query_all(sql, (user_id,))

    def get_saved_product_ids(self, user_id: int) -> set[int]:
        rows = self.db.query_all(
            "SELECT product_id FROM wishlists WHERE user_id = %s",
            (user_id,),
        )
        return {int(r["product_id"]) for r in rows}

    def add_item(self, user_id: int, product_id: int) -> bool:
        existing = self.db.query_one(
            "SELECT id FROM wishlists WHERE user_id = %s AND product_id = %s LIMIT 1",
            (user_id, product_id),
        )
        if existing:
            return False
        self.create({"user_id": user_id, "product_id": product_id})
        return True

    def remove_item(self, user_id: int, product_id: int) -> bool:
        affected = self.db.execute(
            "DELETE FROM wishlists WHERE user_id = %s AND product_id = %s",
            (user_id, product_id),
        )
        return affected > 0

    def count_for_user(self, user_id: int) -> int:
        row = self.db.query_one(
            "SELECT COUNT(*) AS cnt FROM wishlists WHERE user_id = %s",
            (user_id,),
        )
        return int(row["cnt"]) if row else 0
