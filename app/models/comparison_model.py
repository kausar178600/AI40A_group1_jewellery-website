"""Product comparison model (Sprint 3)."""

from __future__ import annotations

from typing import Any

from app.models.base_model import BaseModel

MAX_COMPARE_ITEMS = 4


class ComparisonModel(BaseModel):
    """Stores up to 4 jewellery items selected for side-by-side comparison."""

    table_name = "product_comparisons"
    allowed_columns = frozenset({"user_id", "session_key", "product_id"})

    def _owner_clause(self, user_id: int | None, session_key: str) -> tuple[str, tuple[Any, ...]]:
        if user_id is not None:
            return "pc.user_id = %s", (user_id,)
        return "pc.user_id IS NULL AND pc.session_key = %s", (session_key,)

    def list_items(self, user_id: int | None, session_key: str) -> list[dict[str, Any]]:
        clause, params = self._owner_clause(user_id, session_key)
        sql = (
            "SELECT pc.id AS compare_id, p.id, p.sku, p.slug, p.name, p.material, "
            "p.purity_label, p.net_weight_grams, p.indicative_price_npr, "
            "p.availability_status, p.stock_quantity, p.gemstone_type, "
            "c.name AS category_name, pi.image_url AS primary_image_url "
            "FROM product_comparisons pc "
            "JOIN products p ON p.id = pc.product_id "
            "JOIN categories c ON c.id = p.primary_category_id "
            "LEFT JOIN product_images pi ON pi.product_id = p.id AND pi.is_primary = 1 AND pi.view_type = 'gallery' "
            f"WHERE {clause} AND p.is_active = 1 "
            "ORDER BY pc.created_at ASC, pc.id ASC"
        )
        return self.db.query_all(sql, params)

    def get_product_ids(self, user_id: int | None, session_key: str) -> list[int]:
        return [int(r["id"]) for r in self.list_items(user_id, session_key)]

    def add_item(self, user_id: int | None, session_key: str, product_id: int) -> tuple[bool, str]:
        current = self.get_product_ids(user_id, session_key)
        if product_id in current:
            return True, "Already in comparison."
        if len(current) >= MAX_COMPARE_ITEMS:
            return False, f"You can compare up to {MAX_COMPARE_ITEMS} pieces at a time. Remove one first."
        self.create({"user_id": user_id, "session_key": "" if user_id else session_key, "product_id": product_id})
        return True, "Added to comparison."

    def remove_item(self, user_id: int | None, session_key: str, product_id: int) -> bool:
        if user_id is not None:
            affected = self.db.execute(
                "DELETE FROM product_comparisons WHERE user_id = %s AND product_id = %s",
                (user_id, product_id),
            )
        else:
            affected = self.db.execute(
                "DELETE FROM product_comparisons WHERE user_id IS NULL AND session_key = %s AND product_id = %s",
                (session_key, product_id),
            )
        return affected > 0

    def clear_items(self, user_id: int | None, session_key: str) -> int:
        if user_id is not None:
            return self.db.execute("DELETE FROM product_comparisons WHERE user_id = %s", (user_id,))
        return self.db.execute(
            "DELETE FROM product_comparisons WHERE user_id IS NULL AND session_key = %s",
            (session_key,),
        )
