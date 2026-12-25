"""Product, product image, and itemised price component models (Sprint 2)."""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from app.models.base_model import BaseModel


def _round_npr(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class ProductModel(BaseModel):
    """Jewellery catalogue queries with parameterised search, filters, sort, and pagination."""

    table_name = "products"
    allowed_columns = frozenset(
        {
            "sku",
            "slug",
            "name",
            "collection_id",
            "primary_category_id",
            "material",
            "metal_type",
            "purity_id",
            "purity_label",
            "net_weight_grams",
            "gross_weight_grams",
            "size_label",
            "sizes_or_dimensions",
            "gemstone_type",
            "gemstone_details",
            "making_charge_type",
            "making_charge_value",
            "making_charge_note",
            "stone_charge_npr",
            "hallmark_fee_npr",
            "tax_percent",
            "indicative_price_npr",
            "stock_quantity",
            "availability_status",
            "description",
            "is_featured",
            "is_active",
        }
    )

    def find_detail(self, identifier: int | str) -> dict[str, Any] | None:
        """Fetch a single active product by integer ID or slug with purity, rate, category, collection."""
        is_id = isinstance(identifier, int) or (
            isinstance(identifier, str) and identifier.isdigit()
        )
        where_clause = "p.id = %s" if is_id else "p.slug = %s"
        param = int(identifier) if is_id else str(identifier).strip()

        sql = (
            "SELECT p.*, "
            "c.slug AS primary_category_slug, c.name AS primary_category_name, "
            "col.slug AS collection_slug, col.name AS collection_name, "
            "mp.code AS purity_code, mp.name AS purity_full_name, "
            "mp.fineness_per_thousand, mp.purity_percentage, mp.hallmark_standard, "
            "mp.description AS purity_description, mp.recommended_use AS purity_recommended_use, "
            "mr.rate_code, mr.label AS rate_label, mr.rate_per_gram_npr, "
            "mr.rate_per_tola_npr, mr.last_updated_at AS rate_last_updated_at, "
            "mr.source_note AS rate_source_note, "
            "pi.image_url AS primary_image_url "
            "FROM products p "
            "JOIN categories c ON c.id = p.primary_category_id "
            "LEFT JOIN collections col ON col.id = p.collection_id "
            "LEFT JOIN metal_purity mp ON mp.id = p.purity_id "
            "LEFT JOIN metal_rates mr ON mr.purity_id = p.purity_id "
            "LEFT JOIN product_images pi ON pi.product_id = p.id AND pi.is_primary = 1 AND pi.view_type = 'gallery' "
            f"WHERE {where_clause} AND p.is_active = 1 LIMIT 1"
        )
        return self.db.query_one(sql, (param,))

    def list_filter_options(self) -> dict[str, list[str]]:
        """Return distinct materials and purities present in active products."""
        mats = self.db.query_all(
            "SELECT DISTINCT material FROM products WHERE is_active = 1 ORDER BY material ASC"
        )
        purs = self.db.query_all(
            "SELECT DISTINCT mp.code, mp.fineness_per_thousand FROM products p "
            "JOIN metal_purity mp ON mp.id = p.purity_id "
            "WHERE p.is_active = 1 ORDER BY mp.fineness_per_thousand DESC"
        )
        return {
            "materials": [r["material"] for r in mats],
            "purities": [r["code"] for r in purs],
        }

    def search_and_filter(
        self,
        keyword: str = "",
        category_slugs: list[str] | None = None,
        collection_slug: str = "",
        materials: list[str] | None = None,
        purities: list[str] | None = None,
        min_price: float | None = None,
        max_price: float | None = None,
        availability: str = "",
        sort: str = "default",
        page: int = 1,
        per_page: int = 9,
    ) -> tuple[list[dict[str, Any]], int]:
        """Execute parameterised multi-filter search with sorting and pagination."""
        joins = [
            "JOIN categories c ON c.id = p.primary_category_id",
            "LEFT JOIN collections col ON col.id = p.collection_id",
            "LEFT JOIN metal_purity mp ON mp.id = p.purity_id",
            "LEFT JOIN product_images pi ON pi.product_id = p.id AND pi.is_primary = 1 AND pi.view_type = 'gallery'",
        ]
        conditions = ["p.is_active = 1"]
        params: list[Any] = []

        kw = keyword.strip()
        if kw:
            like = f"%{kw}%"
            conditions.append(
                "(p.name LIKE %s OR p.material LIKE %s OR p.description LIKE %s "
                "OR p.sku LIKE %s OR p.purity_label LIKE %s)"
            )
            params.extend([like, like, like, like, like])

        clean_cats = [s.strip().lower() for s in (category_slugs or []) if s and s.strip() and s != "all"]
        if clean_cats:
            placeholders = ", ".join(["%s"] * len(clean_cats))
            conditions.append(
                "EXISTS (SELECT 1 FROM product_categories pc "
                "JOIN categories cat2 ON cat2.id = pc.category_id "
                f"WHERE pc.product_id = p.id AND cat2.slug IN ({placeholders}))"
            )
            params.extend(clean_cats)

        if collection_slug and collection_slug != "all":
            conditions.append("col.slug = %s")
            params.append(collection_slug.strip().lower())

        clean_mats = [m.strip() for m in (materials or []) if m and m.strip() and m != "all"]
        if clean_mats:
            mat_clauses = []
            for m in clean_mats:
                if m.lower() in {"gold", "silver", "diamond"}:
                    mat_clauses.append("(p.material LIKE %s OR p.metal_type LIKE %s)")
                    params.extend([f"%{m}%", f"%{m}%"])
                else:
                    mat_clauses.append("p.material = %s")
                    params.append(m)
            conditions.append("(" + " OR ".join(mat_clauses) + ")")

        clean_pur = [pu.strip().upper() for pu in (purities or []) if pu and pu.strip()]
        if clean_pur:
            placeholders = ", ".join(["%s"] * len(clean_pur))
            conditions.append(f"mp.code IN ({placeholders})")
            params.extend(clean_pur)

        if min_price is not None:
            conditions.append("p.indicative_price_npr >= %s")
            params.append(float(min_price))

        if max_price is not None:
            conditions.append("p.indicative_price_npr <= %s")
            params.append(float(max_price))

        avail_clean = availability.strip()
        if avail_clean in {"In Stock", "Out of Stock"}:
            conditions.append("p.availability_status = %s")
            params.append(avail_clean)

        where_sql = " WHERE " + " AND ".join(conditions)
        join_sql = " ".join(joins)

        count_sql = f"SELECT COUNT(DISTINCT p.id) AS total FROM products p {join_sql} {where_sql}"
        count_row = self.db.query_one(count_sql, tuple(params))
        total = int(count_row["total"]) if count_row else 0

        order_map = {
            "low": "p.indicative_price_npr ASC, p.id ASC",
            "high": "p.indicative_price_npr DESC, p.id ASC",
            "newest": "p.created_at DESC, p.id DESC",
            "default": "p.is_featured DESC, p.id ASC",
        }
        order_sql = order_map.get(sort, order_map["default"])

        safe_page = max(1, int(page))
        safe_per_page = max(1, int(per_page))
        offset = (safe_page - 1) * safe_per_page

        data_sql = (
            "SELECT DISTINCT p.*, c.slug AS primary_category_slug, c.name AS primary_category_name, "
            "col.name AS collection_name, mp.code AS purity_code, "
            "pi.image_url AS primary_image_url "
            f"FROM products p {join_sql} {where_sql} "
            f"ORDER BY {order_sql} LIMIT %s OFFSET %s"
        )
        rows = self.db.query_all(data_sql, tuple(params) + (safe_per_page, offset))
        return rows, total

    def list_featured(self, limit: int = 8) -> list[dict[str, Any]]:
        sql = (
            "SELECT p.*, c.name AS primary_category_name, mp.code AS purity_code, "
            "pi.image_url AS primary_image_url "
            "FROM products p "
            "JOIN categories c ON c.id = p.primary_category_id "
            "LEFT JOIN metal_purity mp ON mp.id = p.purity_id "
            "LEFT JOIN product_images pi ON pi.product_id = p.id AND pi.is_primary = 1 AND pi.view_type = 'gallery' "
            "WHERE p.is_active = 1 "
            "ORDER BY p.is_featured DESC, p.id ASC LIMIT %s"
        )
        return self.db.query_all(sql, (int(limit),))

    def compute_price_breakdown(self, product: dict[str, Any]) -> dict[str, Any]:
        """Calculate transparent indicative price breakdown from metal rate, weight, making, stone, hallmark, tax."""
        net_weight = Decimal(str(product.get("net_weight_grams") or 0))
        rate_per_gram = Decimal(str(product.get("rate_per_gram_npr") or 0))
        base_metal = _round_npr(net_weight * rate_per_gram)

        making_type = product.get("making_charge_type") or "percentage"
        making_val = Decimal(str(product.get("making_charge_value") or 0))
        if making_type == "flat":
            making_amount = _round_npr(making_val)
        else:
            making_amount = _round_npr(base_metal * (making_val / Decimal("100")))

        stone_charge = _round_npr(Decimal(str(product.get("stone_charge_npr") or 0)))
        hallmark_fee = _round_npr(Decimal(str(product.get("hallmark_fee_npr") or 0)))
        subtotal = _round_npr(base_metal + making_amount + stone_charge + hallmark_fee)

        tax_percent = Decimal(str(product.get("tax_percent") or Decimal("0.13")))
        tax_amount = _round_npr(subtotal * tax_percent)
        total_indicative = _round_npr(subtotal + tax_amount)

        items = [
            {
                "name": "Base Metal Value",
                "formula": f"{net_weight:.2f} g × NPR {rate_per_gram:,.2f}/g ({product.get('purity_label', '')})",
                "amount": float(base_metal),
            },
            {
                "name": "Making Charges",
                "formula": product.get("making_charge_note") or "Artisanal crafting charge",
                "amount": float(making_amount),
            },
        ]
        if stone_charge > 0:
            items.append(
                {
                    "name": "Gemstone / Non-Metal Components",
                    "formula": product.get("gemstone_details") or product.get("gemstone_type") or "Stone setting",
                    "amount": float(stone_charge),
                }
            )
        items.append(
            {
                "name": "Hallmarking & Purity Assay Fee",
                "formula": "Standard assay & hallmarking certification",
                "amount": float(hallmark_fee),
            }
        )

        return {
            "rate_per_gram": float(rate_per_gram),
            "base_metal_value": float(base_metal),
            "making_charges": float(making_amount),
            "stone_charge": float(stone_charge),
            "hallmark_fee": float(hallmark_fee),
            "subtotal": float(subtotal),
            "tax_percent_display": int(round(float(tax_percent) * 100)),
            "tax_amount": float(tax_amount),
            "total_indicative": float(total_indicative),
            "items": items,
        }


class ProductImageModel(BaseModel):
    """Gallery and 360-degree frame images for a product."""

    table_name = "product_images"
    allowed_columns = frozenset(
        {"product_id", "image_url", "caption", "view_type", "is_primary", "sort_order"}
    )

    def list_for_product(self, product_id: int) -> dict[str, list[dict[str, Any]]]:
        sql = (
            "SELECT * FROM product_images WHERE product_id = %s "
            "ORDER BY FIELD(view_type, 'gallery', '360_frame'), sort_order ASC, id ASC"
        )
        rows = self.db.query_all(sql, (product_id,))
        gallery = [r for r in rows if r["view_type"] == "gallery"]
        frames_360 = [r for r in rows if r["view_type"] == "360_frame"]
        return {"gallery": gallery, "frames_360": frames_360}


class PriceComponentModel(BaseModel):
    """Stored itemised price components for a product."""

    table_name = "price_components"
    allowed_columns = frozenset(
        {
            "product_id",
            "component_name",
            "component_type",
            "formula_note",
            "amount_npr",
            "display_order",
        }
    )

    def list_for_product(self, product_id: int) -> list[dict[str, Any]]:
        sql = (
            "SELECT * FROM price_components WHERE product_id = %s "
            "ORDER BY display_order ASC, id ASC"
        )
        return self.db.query_all(sql, (product_id,))
