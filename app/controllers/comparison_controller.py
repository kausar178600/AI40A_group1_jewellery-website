"""Product comparison blueprint and controller (Sprint 3)."""

from __future__ import annotations

from flask import Blueprint, abort, redirect, request

from app.controllers.base_controller import BaseController
from app.models.comparison_model import ComparisonModel
from app.models.product_model import ProductModel

comparison_bp = Blueprint("comparison", __name__)


class ComparisonController(BaseController):
    """Side-by-side jewellery comparison (requires at least 2 products)."""

    def _owner_identity(self) -> tuple[int | None, str]:
        uid = int(self.current_user["id"]) if self.current_user else None
        return uid, "" if uid else self.visitor_session_key()

    def view_comparison(self):
        uid, skey = self._owner_identity()
        items = ComparisonModel(self.db).list_items(uid, skey)
        return self.render("productcomparison.html", compare_items=items)

    def add_item(self, product_id: int):
        product = ProductModel(self.db).find_detail(product_id)
        if not product:
            abort(404)
        uid, skey = self._owner_identity()
        ok, msg = ComparisonModel(self.db).add_item(uid, skey, product_id)
        if ok:
            self.flash_success(f"{product['name']}: {msg}")
        else:
            self.flash_warning(msg)

        next_url = request.form.get("next") or ""
        if next_url.startswith("/") and not next_url.startswith("//"):
            return redirect(next_url)
        return self.redirect_to("comparison.view_comparison")

    def remove_item(self, product_id: int):
        uid, skey = self._owner_identity()
        ComparisonModel(self.db).remove_item(uid, skey, product_id)
        self.flash_info("Removed piece from comparison.")
        next_url = request.form.get("next") or ""
        if next_url.startswith("/") and not next_url.startswith("//"):
            return redirect(next_url)
        return self.redirect_to("comparison.view_comparison")

    def clear_comparison(self):
        uid, skey = self._owner_identity()
        ComparisonModel(self.db).clear_items(uid, skey)
        self.flash_info("Comparison list cleared.")
        return self.redirect_to("comparison.view_comparison")


_controller = ComparisonController()


@comparison_bp.route("/compare", methods=["GET"])
def view_comparison():
    return _controller.view_comparison()


@comparison_bp.route("/compare/add/<int:product_id>", methods=["POST"])
def add_item(product_id: int):
    return _controller.add_item(product_id)


@comparison_bp.route("/compare/remove/<int:product_id>", methods=["POST"])
def remove_item(product_id: int):
    return _controller.remove_item(product_id)


@comparison_bp.route("/compare/clear", methods=["POST"])
def clear_comparison():
    return _controller.clear_comparison()
