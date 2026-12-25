"""Wishlist blueprint and controller (Sprint 3)."""

from __future__ import annotations

from flask import Blueprint, abort, request

from app.controllers.base_controller import BaseController
from app.models.product_model import ProductModel
from app.models.wishlist_model import WishlistModel
from app.services.security import login_required

wishlist_bp = Blueprint("wishlist", __name__)


class WishlistController(BaseController):
    """Customer wishlist management (logged-in customers only)."""

    def view_wishlist(self):
        uid = int(self.current_user["id"])
        model = WishlistModel(self.db)
        items = model.list_for_user(uid)
        unavailable_count = sum(
            1
            for it in items
            if not it.get("is_active")
            or int(it.get("stock_quantity") or 0) <= 0
            or it.get("availability_status") != "In Stock"
        )
        return self.render(
            "wishlist.html",
            wishlist_items=items,
            unavailable_count=unavailable_count,
        )

    def add_to_wishlist(self, product_id: int):
        product = ProductModel(self.db).find_by_id(product_id)
        if not product:
            abort(404)

        uid = int(self.current_user["id"])
        added = WishlistModel(self.db).add_item(uid, product_id)
        if added:
            self.log_activity(
                action="WISHLIST_ADDED",
                details=f"Added {product['name']} ({product['sku']}) to wishlist.",
                entity_type="product",
                entity_id=product_id,
            )
            self.flash_success(f"{product['name']} saved to your wishlist.")
        else:
            self.flash_info(f"{product['name']} is already in your wishlist.")

        next_url = request.form.get("next") or ""
        if next_url.startswith("/") and not next_url.startswith("//"):
            from flask import redirect
            return redirect(next_url)
        return self.redirect_to("wishlist.view_wishlist")

    def remove_from_wishlist(self, product_id: int):
        uid = int(self.current_user["id"])
        removed = WishlistModel(self.db).remove_item(uid, product_id)
        if removed:
            self.log_activity(
                action="WISHLIST_REMOVED",
                details=f"Removed product #{product_id} from wishlist.",
                entity_type="product",
                entity_id=product_id,
            )
            self.flash_success("Removed piece from your wishlist.")
        else:
            self.flash_info("Item was not in your wishlist.")
        return self.redirect_to("wishlist.view_wishlist")


_controller = WishlistController()


@wishlist_bp.route("/wishlist", methods=["GET"])
@login_required
def view_wishlist():
    return _controller.view_wishlist()


@wishlist_bp.route("/wishlist/add/<int:product_id>", methods=["POST"])
@login_required
def add_to_wishlist(product_id: int):
    return _controller.add_to_wishlist(product_id)


@wishlist_bp.route("/wishlist/remove/<int:product_id>", methods=["POST"])
@login_required
def remove_from_wishlist(product_id: int):
    return _controller.remove_from_wishlist(product_id)
