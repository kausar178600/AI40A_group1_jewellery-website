"""Shopping cart blueprint and controller (Sprint 3)."""

from __future__ import annotations

from flask import Blueprint, abort, redirect, request

from app.controllers.base_controller import BaseController
from app.models.address_model import AddressModel
from app.models.cart_model import CartModel
from app.models.product_model import ProductModel

cart_bp = Blueprint("cart", __name__)


class CartController(BaseController):
    """Persistent MySQL shopping cart with stock & price checks."""

    def _owner_identity(self) -> tuple[int | None, str]:
        uid = int(self.current_user["id"]) if self.current_user else None
        return uid, "" if uid else self.visitor_session_key()

    def view_cart(self):
        uid, skey = self._owner_identity()
        cart_model = CartModel(self.db)
        raw_items = cart_model.list_items(uid, skey)
        summary = cart_model.summarize(raw_items)
        addresses = AddressModel(self.db).list_for_user(uid) if uid else []
        return self.render(
            "shopingcart.html",
            cart_summary=summary,
            addresses=addresses,
        )

    def add_item(self, product_id: int):
        product = ProductModel(self.db).find_by_id(product_id)
        if not product:
            abort(404)
        uid, skey = self._owner_identity()
        ok, msg = CartModel(self.db).add_or_increment(uid, skey, product)
        if ok:
            self.flash_success(msg)
        else:
            self.flash_error(msg)

        next_url = request.form.get("next") or ""
        if next_url.startswith("/") and not next_url.startswith("//"):
            return redirect(next_url)
        return self.redirect_to("cart.view_cart")

    def update_quantity(self, product_id: int):
        product = ProductModel(self.db).find_by_id(product_id)
        if not product:
            abort(404)
        try:
            qty = int((request.form.get("quantity") or "1").strip())
        except ValueError:
            self.flash_error("Enter a valid numeric quantity.")
            return self.redirect_to("cart.view_cart"), 400

        uid, skey = self._owner_identity()
        ok, msg = CartModel(self.db).set_quantity(
            uid, skey, product_id, qty, int(product.get("stock_quantity") or 0)
        )
        if ok:
            self.flash_info(msg)
        else:
            self.flash_error(msg)
        return self.redirect_to("cart.view_cart")

    def remove_item(self, product_id: int):
        uid, skey = self._owner_identity()
        CartModel(self.db).remove_item(uid, skey, product_id)
        self.flash_info("Removed item from cart.")
        return self.redirect_to("cart.view_cart")

    def clear_cart(self):
        uid, skey = self._owner_identity()
        CartModel(self.db).clear_cart(uid, skey)
        self.flash_info("Your cart has been cleared.")
        return self.redirect_to("cart.view_cart")


_controller = CartController()


@cart_bp.route("/cart", methods=["GET"])
def view_cart():
    return _controller.view_cart()


@cart_bp.route("/cart/add/<int:product_id>", methods=["POST"])
def add_item(product_id: int):
    return _controller.add_item(product_id)


@cart_bp.route("/cart/update/<int:product_id>", methods=["POST"])
def update_quantity(product_id: int):
    return _controller.update_quantity(product_id)


@cart_bp.route("/cart/remove/<int:product_id>", methods=["POST"])
def remove_item(product_id: int):
    return _controller.remove_item(product_id)


@cart_bp.route("/cart/clear", methods=["POST"])
def clear_cart():
    return _controller.clear_cart()
