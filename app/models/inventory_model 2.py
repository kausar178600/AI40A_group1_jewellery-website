"""Inventory & stock movement log model (Sprint 5)."""

from __future__ import annotations

from typing import Any

from app.models.base_model import BaseModel


class InventoryModel(BaseModel):
    """Stock management, low-stock flagging, and audit trail in inventory_logs."""

    table_name = "inventory_logs"
    allowed_columns = frozenset(
        {
            "product_id",
            "previous_quantity",
            "new_quantity",
            "change_delta",
            "low_stock_threshold",
            "reason",
            "staff_id",
        }
    )

    def list_stock_overview(self) -> list[dict[str, Any]]:
        sql = (
            "SELECT p.id, p.sku, p.slug, p.name, p.material, p.stock_quantity, "
            "p.low_stock_threshold, p.availability_status, p.is_active, c.name AS category_name "
            "FROM products p "
            "JOIN categories c ON c.id = p.primary_category_id "
            "WHERE p.is_active = 1 "
            "ORDER BY (p.stock_quantity = 0) DESC, (p.stock_quantity <= p.low_stock_threshold) DESC, p.stock_quantity ASC, p.id ASC"
        )
        return self.db.query_all(sql)

    def list_recent_logs(self, limit: int = 30) -> list[dict[str, Any]]:
        sql = (
            "SELECT il.*, p.sku, p.name AS product_name, u.full_name AS staff_name "
            "FROM inventory_logs il "
            "JOIN products p ON p.id = il.product_id "
            "JOIN users u ON u.id = il.staff_id "
            "ORDER BY il.created_at DESC, il.id DESC LIMIT %s"
        )
        return self.db.query_all(sql, (int(limit),))

    def record_stock_change(
        self,
        product_id: int,
        new_quantity: int,
        low_stock_threshold: int,
        reason: str,
        staff_id: int,
    ) -> dict[str, Any] | None:
        product = self.db.query_one(
            "SELECT id, sku, name, stock_quantity FROM products WHERE id = %s LIMIT 1",
            (product_id,),
        )
        if not product:
            return None

        prev_qty = int(product["stock_quantity"])
        delta = new_quantity - prev_qty
        new_status = "In Stock" if new_quantity > 0 else "Out of Stock"

        self.db.execute(
            "UPDATE products SET stock_quantity = %s, low_stock_threshold = %s, availability_status = %s WHERE id = %s",
            (new_quantity, low_stock_threshold, new_status, product_id),
        )
        log_id = self.create(
            {
                "product_id": product_id,
                "previous_quantity": prev_qty,
                "new_quantity": new_quantity,
                "change_delta": delta,
                "low_stock_threshold": low_stock_threshold,
                "reason": reason[:255],
                "staff_id": staff_id,
            }
        )
        return {
            "log_id": log_id,
            "sku": product["sku"],
            "name": product["name"],
            "previous_quantity": prev_qty,
            "new_quantity": new_quantity,
            "availability_status": new_status,
        }
