"""Shopping cart model (Sprint 3)."""

from __future__ import annotations

from typing import Any

from app.models.base_model import BaseModel


class CartModel(BaseModel):
    """Persistent MySQL shopping cart for guests (session_key) and customers (user_id)."""

    table_name = "cart_items"
    allowed_columns = frozenset({"user_id", "session_key", "product_id", "quantity"})

    def _owner_where(self, user_id: int | None, session_key: str) -> tuple[str, tuple[Any, ...]]:
        if user_id is not None:
            return "ci.user_id = %s", (user_id,)
        return "ci.user_id IS NULL AND ci.session_key = %s", (session_key,)

    def list_items(self, user_id: int | None, session_key: str) -> list[dict[str, Any]]:
        where, params = self._owner_where(user_id, session_key)
        sql = (
            "SELECT ci.id AS cart_item_id, ci.quantity, "
            "p.id, p.sku, p.slug, p.name, p.material, p.purity_label, "
            "p.indicative_price_npr, p.stock_quantity, p.availability_status, p.is_active, "
            "c.name AS category_name, pi.image_url AS primary_image_url "
            "FROM cart_items ci "
            "JOIN products p ON p.id = ci.product_id "
            "JOIN categories c ON c.id = p.primary_category_id "
            "LEFT JOIN product_images pi ON pi.product_id = p.id AND pi.is_primary = 1 AND pi.view_type = 'gallery' "
            f"WHERE {where} "
            "ORDER BY ci.created_at ASC, ci.id ASC"
        )
        return self.db.query_all(sql, params)

    def count_units(self, user_id: int | None, session_key: str) -> int:
        where, params = self._owner_where(user_id, session_key)
        row = self.db.query_one(
            f"SELECT COALESCE(SUM(ci.quantity), 0) AS units FROM cart_items ci WHERE {where}",
            params,
        )
        return int(row["units"]) if row else 0

    def find_line(self, user_id: int | None, session_key: str, product_id: int) -> dict[str, Any] | None:
        if user_id is not None:
            return self.db.query_one(
                "SELECT * FROM cart_items WHERE user_id = %s AND product_id = %s LIMIT 1",
                (user_id, product_id),
            )
        return self.db.query_one(
            "SELECT * FROM cart_items WHERE user_id IS NULL AND session_key = %s AND product_id = %s LIMIT 1",
            (session_key, product_id),
        )

    def add_or_increment(
        self, user_id: int | None, session_key: str, product: dict[str, Any]
    ) -> tuple[bool, str]:
        if not product or not product.get("is_active"):
            return False, "This jewellery piece is unavailable."
        price = float(product.get("indicative_price_npr") or 0)
        stock = int(product.get("stock_quantity") or 0)
        if price <= 0:
            return False, f"{product['name']} does not have a price recorded yet."
        if stock <= 0 or product.get("availability_status") != "In Stock":
            return False, f"{product['name']} is currently out of stock."

        line = self.find_line(user_id, session_key, int(product["id"]))
        if line:
            new_qty = int(line["quantity"]) + 1
            if new_qty > stock:
                return False, f"Only {stock} unit(s) of {product['name']} available."
            self.update(int(line["id"]), {"quantity": new_qty})
        else:
            self.create(
                {
                    "user_id": user_id,
                    "session_key": "" if user_id else session_key,
                    "product_id": int(product["id"]),
                    "quantity": 1,
                }
            )
        return True, f"{product['name']} added to your cart."

    def set_quantity(
        self, user_id: int | None, session_key: str, product_id: int, quantity: int, max_stock: int
    ) -> tuple[bool, str]:
        line = self.find_line(user_id, session_key, product_id)
        if not line:
            return False, "Item not found in cart."
        if quantity < 1:
            self.delete(int(line["id"]))
            return True, "Item removed from cart."
        if max_stock > 0 and quantity > max_stock:
            self.update(int(line["id"]), {"quantity": max_stock})
            return True, f"Quantity adjusted to maximum available ({max_stock})."
        self.update(int(line["id"]), {"quantity": quantity})
        return True, "Cart updated."

    def remove_item(self, user_id: int | None, session_key: str, product_id: int) -> bool:
        if user_id is not None:
            affected = self.db.execute(
                "DELETE FROM cart_items WHERE user_id = %s AND product_id = %s",
                (user_id, product_id),
            )
        else:
            affected = self.db.execute(
                "DELETE FROM cart_items WHERE user_id IS NULL AND session_key = %s AND product_id = %s",
                (session_key, product_id),
            )
        return affected > 0

    def clear_cart(self, user_id: int | None, session_key: str) -> int:
        if user_id is not None:
            return self.db.execute("DELETE FROM cart_items WHERE user_id = %s", (user_id,))
        return self.db.execute(
            "DELETE FROM cart_items WHERE user_id IS NULL AND session_key = %s",
            (session_key,),
        )

    def summarize(self, items: list[dict[str, Any]]) -> dict[str, Any]:
        eligible: list[dict[str, Any]] = []
        blocked: list[dict[str, Any]] = []
        units = 0
        subtotal = 0.0
        for it in items:
            price = float(it.get("indicative_price_npr") or 0)
            stock = int(it.get("stock_quantity") or 0)
            is_buyable = bool(
                it.get("is_active")
                and price > 0
                and stock > 0
                and it.get("availability_status") == "In Stock"
            )
            qty = int(it["quantity"])
            line_total = round(price * qty, 2) if is_buyable else 0.0
            enriched = {**it, "is_buyable": is_buyable, "line_total": line_total}
            if is_buyable:
                eligible.append(enriched)
                units += qty
                subtotal += line_total
            else:
                blocked.append(enriched)
        return {
            "items": eligible + blocked,
            "eligible_items": eligible,
            "blocked_items": blocked,
            "units": units,
            "subtotal": round(subtotal, 2),
        }
