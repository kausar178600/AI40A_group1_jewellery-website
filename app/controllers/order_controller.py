"""Order request blueprint and controller (Sprint 3)."""

from __future__ import annotations

from datetime import datetime, timezone

from flask import Blueprint, abort, request

from app.controllers.base_controller import BaseController
from app.models.address_model import AddressModel
from app.models.cart_model import CartModel
from app.models.delivery_model import DeliveryTrackingModel
from app.models.order_model import OrderItemModel, OrderModel
from app.services.security import login_required, role_required

order_bp = Blueprint("orders", __name__)

ALLOWED_ORDER_STATUSES = {
    "pending",
    "confirmed",
    "in_progress",
    "ready",
    "dispatched",
    "delivered",
    "cancelled",
}


class OrderController(BaseController):
    """Customer order request submission and staff order confirmation."""

    def list_customer_orders(self):
        uid = int(self.current_user["id"])
        orders = OrderModel(self.db).list_for_user(uid)
        return self.render("orders.html", orders=orders, staff_mode=False)

    def submit_order_request(self):
        uid = int(self.current_user["id"])
        cart_model = CartModel(self.db)
        raw_items = cart_model.list_items(uid, "")
        summary = cart_model.summarize(raw_items)

        if not raw_items:
            self.flash_error("Your cart is empty. Add jewellery items before submitting an order request.")
            return self.redirect_to("cart.view_cart"), 400

        if summary["blocked_items"]:
            names = ", ".join(it["name"] for it in summary["blocked_items"])
            self.flash_error(
                f"Cannot submit order request: {names} is currently unavailable or out of stock. Remove unavailable items first."
            )
            return self.redirect_to("cart.view_cart"), 400

        eligible = summary["eligible_items"]
        if not eligible:
            self.flash_error("No eligible items available in your cart.")
            return self.redirect_to("cart.view_cart"), 400

        address_id_raw = (request.form.get("address_id") or "").strip()
        address_id: int | None = None
        if address_id_raw:
            try:
                cand_id = int(address_id_raw)
                owned = AddressModel(self.db).find_owned(cand_id, uid)
                if not owned:
                    abort(403)
                address_id = cand_id
            except ValueError:
                self.flash_error("Invalid delivery address selected.")
                return self.redirect_to("cart.view_cart"), 400

        customer_notes = (request.form.get("customer_notes") or "").strip()[:1000]
        order_model = OrderModel(self.db)
        item_model = OrderItemModel(self.db)
        ref = order_model.generate_reference()

        order_id = order_model.create(
            {
                "order_reference": ref,
                "user_id": uid,
                "address_id": address_id,
                "status": "pending",
                "total_indicative_npr": summary["subtotal"],
                "customer_notes": customer_notes,
                "staff_notes": "",
            }
        )

        for it in eligible:
            unit_price = float(it["indicative_price_npr"])
            qty = int(it["quantity"])
            item_model.create(
                {
                    "order_id": order_id,
                    "product_id": int(it["id"]),
                    "product_name": it["name"],
                    "sku": it["sku"],
                    "quantity": qty,
                    "unit_indicative_npr": unit_price,
                    "line_total_npr": round(unit_price * qty, 2),
                }
            )

        # Create initial delivery/collection tracking record
        DeliveryTrackingModel(self.db).create(
            {
                "order_id": order_id,
                "fulfilment_mode": "delivery" if address_id else "collection",
                "status": "preparing",
                "tracking_reference": f"JN-TRK-{ref.split('-')[-1]}",
                "collection_instructions": "Staff will confirm dispatch or showroom collection once verified.",
                "updated_by": None,
                "status_timestamp": datetime.now(timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%d %H:%M:%S"),
            }
        )

        cart_model.clear_cart(uid, "")
        self.notify_user(
            user_id=uid,
            event_type="order_submitted",
            title=f"Order request {ref} submitted",
            message=f"Your order request {ref} (NPR {summary['subtotal']:,.0f} indicative) is pending staff confirmation.",
        )
        self.log_activity(
            action="ORDER_REQUEST_SUBMITTED",
            details=f"Submitted order request {ref} for {summary['units']} item(s).",
            user_id=uid,
            entity_type="order",
            entity_id=order_id,
        )
        self.flash_success(f"Order request {ref} submitted! Final price will be confirmed by authorised staff.")
        return self.redirect_to("orders.view_order_detail", order_reference=ref)

    def view_order_detail(self, order_reference: str):
        order_model = OrderModel(self.db)
        order = order_model.find_by_reference(order_reference)
        if not order:
            abort(404)

        is_staff = (self.current_user.get("role_name") or "") in {
            "admin",
            "manager",
            "shop_staff",
            "inventory_staff",
            "workshop_staff",
        }
        if not is_staff and int(order["user_id"]) != int(self.current_user["id"]):
            abort(403)

        items = OrderItemModel(self.db).list_for_order(int(order["id"]))
        tracking = DeliveryTrackingModel(self.db).find_by_order(int(order["id"]))
        return self.render(
            "order_detail.html",
            order=order,
            items=items,
            tracking=tracking,
            is_staff=is_staff,
        )

    def staff_orders(self):
        status_filter = (request.args.get("status") or "all").strip().lower()
        orders = OrderModel(self.db).list_all_for_staff(status_filter)
        return self.render("orders.html", orders=orders, staff_mode=True, status_filter=status_filter)

    def staff_update_order(self, order_reference: str):
        order_model = OrderModel(self.db)
        order = order_model.find_by_reference(order_reference)
        if not order:
            abort(404)

        new_status = (request.form.get("status") or "").strip().lower()
        if new_status not in ALLOWED_ORDER_STATUSES:
            self.flash_error("Invalid order status.")
            return self.redirect_to("orders.view_order_detail", order_reference=order_reference), 400

        confirmed_raw = (request.form.get("confirmed_price_npr") or "").strip()
        confirmed_price = order.get("confirmed_price_npr")
        if confirmed_raw:
            try:
                val = float(confirmed_raw)
                if val <= 0:
                    raise ValueError
                confirmed_price = round(val, 2)
            except ValueError:
                self.flash_error("Confirmed price must be a positive NPR amount.")
                return self.redirect_to("orders.view_order_detail", order_reference=order_reference), 400

        staff_notes = (request.form.get("staff_notes") or "").strip()[:1000]
        order_model.update(
            int(order["id"]),
            {
                "status": new_status,
                "confirmed_price_npr": confirmed_price,
                "staff_notes": staff_notes,
                "confirmed_by": int(self.current_user["id"]),
            },
        )
        self.notify_user(
            user_id=int(order["user_id"]),
            event_type="order_status_changed",
            title=f"Order {order_reference} updated",
            message=f"Your order {order_reference} status is now '{new_status.replace('_', ' ')}'.",
        )
        self.log_activity(
            action="ORDER_STATUS_UPDATED",
            details=f"Updated order {order_reference} to {new_status}.",
            entity_type="order",
            entity_id=int(order["id"]),
        )
        self.flash_success(f"Order {order_reference} updated.")
        return self.redirect_to("orders.view_order_detail", order_reference=order_reference)


_controller = OrderController()


@order_bp.route("/orders", methods=["GET"])
@login_required
def list_customer_orders():
    return _controller.list_customer_orders()


@order_bp.route("/orders/submit", methods=["POST"])
@login_required
def submit_order_request():
    return _controller.submit_order_request()


@order_bp.route("/orders/<order_reference>", methods=["GET"])
@login_required
def view_order_detail(order_reference: str):
    return _controller.view_order_detail(order_reference)


@order_bp.route("/staff/orders", methods=["GET"])
@login_required
@role_required("admin", "manager", "shop_staff")
def staff_orders():
    return _controller.staff_orders()


@order_bp.route("/staff/orders/<order_reference>/status", methods=["POST"])
@login_required
@role_required("admin", "manager", "shop_staff")
def staff_update_order(order_reference: str):
    return _controller.staff_update_order(order_reference)
