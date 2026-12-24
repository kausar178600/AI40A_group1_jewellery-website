"""Delivery & showroom collection tracking blueprint and controller (Sprint 4)."""

from __future__ import annotations

from datetime import datetime, timezone

from flask import Blueprint, abort, request

from app.controllers.base_controller import BaseController
from app.models.delivery_model import DeliveryTrackingModel
from app.models.order_model import OrderModel
from app.services.security import login_required, role_required

delivery_bp = Blueprint("delivery", __name__)

STAFF_ROLES = {"admin", "manager", "shop_staff", "workshop_staff"}
ALLOWED_DELIVERY_STATUSES = {
    "preparing",
    "dispatched",
    "in_transit",
    "ready_for_collection",
    "delivered",
}


class DeliveryController(BaseController):
    """Customer order tracking and staff dispatch/collection updates."""

    def _is_staff(self) -> bool:
        return (self.current_user.get("role_name") or "").lower() in STAFF_ROLES

    def list_tracking(self):
        uid = int(self.current_user["id"])
        is_staff = self._is_staff()
        model = DeliveryTrackingModel(self.db)
        rows = model.list_all_for_staff() if is_staff else model.list_for_user(uid)
        return self.render("delivery.html", deliveries=rows, selected=None, is_staff=is_staff)

    def view_order_tracking(self, order_reference: str):
        order = OrderModel(self.db).find_by_reference(order_reference)
        if not order:
            abort(404)
        is_staff = self._is_staff()
        uid = int(self.current_user["id"])
        if not is_staff and int(order["user_id"]) != uid:
            abort(403)

        model = DeliveryTrackingModel(self.db)
        rows = model.list_all_for_staff() if is_staff else model.list_for_user(uid)
        selected = model.find_by_order(int(order["id"]))
        return self.render(
            "delivery.html",
            deliveries=rows,
            selected={"order": order, "tracking": selected},
            is_staff=is_staff,
        )

    def staff_update_tracking(self, order_reference: str):
        order = OrderModel(self.db).find_by_reference(order_reference)
        if not order:
            abort(404)

        mode = (request.form.get("fulfilment_mode") or "delivery").strip().lower()
        status = (request.form.get("status") or "").strip().lower()
        tracking_ref = (request.form.get("tracking_reference") or "").strip()[:100]
        instructions = (request.form.get("collection_instructions") or "").strip()[:255]

        if mode not in {"delivery", "collection"} or status not in ALLOWED_DELIVERY_STATUSES:
            self.flash_error("Invalid fulfilment mode or delivery status.")
            return self.redirect_to("delivery.view_order_tracking", order_reference=order_reference), 400

        now_str = datetime.now(timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%d %H:%M:%S")
        model = DeliveryTrackingModel(self.db)
        existing = model.find_by_order(int(order["id"]))
        payload = {
            "fulfilment_mode": mode,
            "status": status,
            "tracking_reference": tracking_ref,
            "collection_instructions": instructions,
            "updated_by": int(self.current_user["id"]),
            "status_timestamp": now_str,
        }
        if existing:
            model.update(int(existing["id"]), payload)
        else:
            payload["order_id"] = int(order["id"])
            model.create(payload)

        if status in {"dispatched", "delivered"}:
            OrderModel(self.db).update(int(order["id"]), {"status": status})

        self.notify_user(
            user_id=int(order["user_id"]),
            event_type="delivery_updated",
            title=f"Delivery update for {order_reference}",
            message=f"Order {order_reference} is now '{status.replace('_', ' ')}'.",
        )
        self.log_activity(
            action="DELIVERY_TRACKING_UPDATED",
            details=f"Updated delivery for {order_reference} to {status}.",
            entity_type="order",
            entity_id=int(order["id"]),
        )
        self.flash_success(f"Tracking updated for {order_reference}.")
        return self.redirect_to("delivery.view_order_tracking", order_reference=order_reference)


_controller = DeliveryController()


@delivery_bp.route("/delivery", methods=["GET"])
@login_required
def list_tracking():
    return _controller.list_tracking()


@delivery_bp.route("/delivery/<order_reference>", methods=["GET"])
@login_required
def view_order_tracking(order_reference: str):
    return _controller.view_order_tracking(order_reference)


@delivery_bp.route("/staff/delivery/<order_reference>/update", methods=["POST"])
@login_required
@role_required("admin", "manager", "shop_staff", "workshop_staff")
def staff_update_tracking(order_reference: str):
    return _controller.staff_update_tracking(order_reference)
