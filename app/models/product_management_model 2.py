"""Shop staff product management model (Sprint 5)."""

from __future__ import annotations

import re
from typing import Any

from app.models.product_model import ProductModel


def _slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.strip().lower()).strip("-")
    return s or "jewellery-piece"


class ProductManagementModel(ProductModel):
    """Creates, updates, and archives product records with category mappings."""

    def list_all_for_staff(self) -> list[dict[str, Any]]:
        sql = (
            "SELECT p.*, c.name AS primary_category_name, mp.code AS purity_code "
            "FROM products p "
            "JOIN categories c ON c.id = p.primary_category_id "
            "LEFT JOIN metal_purity mp ON mp.id = p.purity_id "
            "ORDER BY p.is_active DESC, p.updated_at DESC, p.id DESC"
        )
        return self.db.query_all(sql)

    def unique_slug(self, name: str, exclude_id: int | None = None) -> str:
        base = _slugify(name)
        candidate = base
        idx = 2
        while True:
            row = self.db.query_one("SELECT id FROM products WHERE slug = %s LIMIT 1", (candidate,))
            if not row or (exclude_id is not None and int(row["id"]) == exclude_id):
                return candidate
            candidate = f"{base}-{idx}"
            idx += 1

    def sync_categories(self, product_id: int, category_ids: list[int]) -> None:
        self.db.execute("DELETE FROM product_categories WHERE product_id = %s", (product_id,))
        clean_ids = sorted({int(cid) for cid in category_ids if int(cid) > 0})
        if clean_ids:
            self.db.execute_many(
                "INSERT INTO product_categories (product_id, category_id) VALUES (%s, %s)",
                [(product_id, cid) for cid in clean_ids],
            )

    def archive_or_restore(self, product_id: int, active: bool) -> int:
        return self.update(product_id, {"is_active": 1 if active else 0})
