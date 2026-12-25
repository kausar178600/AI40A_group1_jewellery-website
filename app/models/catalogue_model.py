"""Category, collection, metal purity, and demonstrative metal rate models."""

from __future__ import annotations

from typing import Any

from app.models.base_model import BaseModel


class CategoryModel(BaseModel):
    """Jewellery categories (Gold, Silver, Rings, Necklaces, etc.)."""

    table_name = "categories"
    allowed_columns = frozenset(
        {"slug", "name", "description", "display_order", "is_active"}
    )

    def list_active_with_counts(self) -> list[dict[str, Any]]:
        sql = (
            "SELECT c.*, COUNT(DISTINCT pc.product_id) AS product_count "
            "FROM categories c "
            "LEFT JOIN product_categories pc ON pc.category_id = c.id "
            "LEFT JOIN products p ON p.id = pc.product_id AND p.is_active = 1 "
            "WHERE c.is_active = 1 "
            "GROUP BY c.id "
            "ORDER BY c.display_order ASC, c.id ASC"
        )
        return self.db.query_all(sql)

    def find_by_slug(self, slug: str) -> dict[str, Any] | None:
        return self.find_by_field("slug", slug.strip().lower(), many=False)  # type: ignore[return-value]


class CollectionModel(BaseModel):
    """Curated jewellery collections."""

    table_name = "collections"
    allowed_columns = frozenset({"slug", "name", "description", "occasion", "is_active"})

    def list_active_with_counts(self) -> list[dict[str, Any]]:
        sql = (
            "SELECT col.*, COUNT(p.id) AS product_count "
            "FROM collections col "
            "LEFT JOIN products p ON p.collection_id = col.id AND p.is_active = 1 "
            "WHERE col.is_active = 1 "
            "GROUP BY col.id "
            "ORDER BY col.id ASC"
        )
        return self.db.query_all(sql)

    def find_by_slug(self, slug: str) -> dict[str, Any] | None:
        return self.find_by_field("slug", slug.strip().lower(), many=False)  # type: ignore[return-value]


class MetalPurityModel(BaseModel):
    """Gold & silver purity reference data (US-09)."""

    table_name = "metal_purity"
    allowed_columns = frozenset(
        {
            "code",
            "name",
            "metal_type",
            "fineness_per_thousand",
            "purity_percentage",
            "hallmark_standard",
            "description",
            "recommended_use",
        }
    )

    def list_all_ordered(self) -> list[dict[str, Any]]:
        sql = (
            "SELECT * FROM metal_purity "
            "ORDER BY FIELD(metal_type, 'Gold', 'Silver'), fineness_per_thousand DESC"
        )
        return self.db.query_all(sql)


class MetalRateModel(BaseModel):
    """Indicative / demonstrative gold & silver rates (US-10)."""

    table_name = "metal_rates"
    allowed_columns = frozenset(
        {
            "purity_id",
            "rate_code",
            "label",
            "rate_per_gram_npr",
            "rate_per_tola_npr",
            "is_demonstrative",
            "source_note",
            "last_updated_at",
        }
    )

    def list_all_with_purity(self) -> list[dict[str, Any]]:
        sql = (
            "SELECT mr.*, mp.code AS purity_code, mp.name AS purity_name, mp.metal_type "
            "FROM metal_rates mr "
            "JOIN metal_purity mp ON mp.id = mr.purity_id "
            "ORDER BY FIELD(mp.metal_type, 'Gold', 'Silver'), mr.rate_per_gram_npr DESC"
        )
        return self.db.query_all(sql)

    def find_by_purity_id(self, purity_id: int) -> dict[str, Any] | None:
        sql = (
            "SELECT mr.*, mp.code AS purity_code, mp.name AS purity_name, mp.metal_type "
            "FROM metal_rates mr "
            "JOIN metal_purity mp ON mp.id = mr.purity_id "
            "WHERE mr.purity_id = %s LIMIT 1"
        )
        return self.db.query_one(sql, (purity_id,))

    def latest_updated_timestamp(self) -> Any:
        row = self.db.query_one("SELECT MAX(last_updated_at) AS latest FROM metal_rates")
        return row["latest"] if row else None
