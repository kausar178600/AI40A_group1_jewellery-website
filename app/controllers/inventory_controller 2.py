"""Inventory stock management blueprint and controller (Sprint 5)."""

from __future__ import annotations

from flask import Blueprint, abort, request

from app.controllers.base_controller import BaseController
from app.models.inventory_model import InventoryModel
from app.services.security import login_required, role_required

inventory_bp = Blueprint("inventory", __name__)


class InventoryController(BaseController):
    """Inventory staff stock adjustments, low-stock flags, and audit history."""

    def view_inventory(self):
        model = InventoryModel(self.db)
        items = model.list_stock_overview()
        logs = model.list_recent_logs(limit=30)
        low_count = sum(
            1
            for it in items
            if 0 < int(it["stock_quantity"]) <= int(it["low_stock_threshold"])
        )
        out_count = sum(1 for it in items if int(it["stock_quantity"]) <= 0)
        return self.render(
            "inventory.html",
            items=items,
            logs=logs,
            low_count=low_count,
            out_count=out_count,
        )

    def update_stock(self, product_id: int):
        qty_raw = (request.form.get("stock_quantity") or "").strip()
        threshold_raw = (request.form.get("low_stock_threshold") or "3").strip()
        reason = (request.form.get("reason") or "").strip()

        try:
            new_qty = int(qty_raw)
            threshold = int(threshold_raw)
            if new_qty < 0 or threshold < 0:
                raise ValueError
        except ValueError:
            self.flash_error("Stock quantity and low-stock threshold must be non-negative integers.")
            return self.redirect_to("inventory.view_inventory"), 400

        if len(reason) < 3:
            self.flash_error("Provide a reason for the stock change (min 3 characters).")
            return self.redirect_to("inventory.view_inventory"), 400

        result = InventoryModel(self.db).record_stock_change(
            product_id=product_id,
            new_quantity=new_qty,
            low_stock_threshold=threshold,
            reason=reason,
            staff_id=int(self.current_user["id"]),
        )
        if not result:
            abort(404)

        self.log_activity(
            action="INVENTORY_STOCK_UPDATED",
            details=(
                f"Updated stock for {result['sku']} from {result['previous_quantity']} "
                f"to {result['new_quantity']} ({reason})."
            ),
            entity_type="product",
            entity_id=product_id,
        )
        self.flash_success(
            f"Stock for {result['name']} updated to {result['new_quantity']} ({result['availability_status']})."
        )
        return self.redirect_to("inventory.view_inventory")


_controller = InventoryController()


@inventory_bp.route("/staff/inventory", methods=["GET"])
@login_required
@role_required("admin", "manager", "inventory_staff")
def view_inventory():
    return _controller.view_inventory()


@inventory_bp.route("/staff/inventory/<int:product_id>/update", methods=["POST"])
@login_required
@role_required("admin", "manager", "inventory_staff")
def update_stock(product_id: int):
    return _controller.update_stock(product_id)
