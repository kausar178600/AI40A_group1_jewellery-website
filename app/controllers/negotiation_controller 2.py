"""Price negotiation and customer-staff chat blueprint and controller (Sprint 3)."""

from __future__ import annotations

from flask import Blueprint, abort, request

from app.controllers.base_controller import BaseController
from app.models.negotiation_model import NegotiationMessageModel, NegotiationModel
from app.models.order_model import OrderModel
from app.models.product_model import ProductModel
from app.services.security import login_required, role_required

negotiation_bp = Blueprint("negotiations", __name__)

STAFF_ROLES = {"admin", "manager", "shop_staff"}


class NegotiationController(BaseController):
    """Customer price negotiation and shop staff conversation threads."""

    def _is_staff(self) -> bool:
        return (self.current_user.get("role_name") or "").lower() in STAFF_ROLES

    def list_threads(self):
        uid = int(self.current_user["id"])
        model = NegotiationModel(self.db)
        threads = model.list_all_for_staff() if self._is_staff() else model.list_for_user(uid)
        products = ProductModel(self.db).find_all(order_by="name", limit=50)
        orders = OrderModel(self.db).list_for_user(uid)
        return self.render(
            "negotiations.html",
            threads=threads,
            active_thread=None,
            messages=[],
            products=products,
            orders=orders,
            is_staff=self._is_staff(),
        )

    def start_thread(self):
        uid = int(self.current_user["id"])
        subject = (request.form.get("subject") or "").strip()
        message = (request.form.get("message") or "").strip()
        product_id_raw = (request.form.get("product_id") or "").strip()
        order_id_raw = (request.form.get("order_id") or "").strip()
        proposed_raw = (request.form.get("proposed_price_npr") or "").strip()

        if len(subject) < 3 or len(subject) > 180:
            self.flash_error("Enter a subject (3 to 180 characters).")
            return self.redirect_to("negotiations.list_threads"), 400
        if len(message) < 2:
            self.flash_error("Enter a message for shop staff.")
            return self.redirect_to("negotiations.list_threads"), 400

        proposed_price: float | None = None
        if proposed_raw:
            try:
                proposed_price = round(float(proposed_raw), 2)
                if proposed_price <= 0:
                    raise ValueError
            except ValueError:
                self.flash_error("Proposed price must be a positive NPR amount.")
                return self.redirect_to("negotiations.list_threads"), 400

        product_id = int(product_id_raw) if product_id_raw.isdigit() else None
        if product_id and not ProductModel(self.db).find_by_id(product_id):
            abort(404)

        order_id = int(order_id_raw) if order_id_raw.isdigit() else None
        if order_id:
            ord_row = OrderModel(self.db).find_by_id(order_id)
            if not ord_row:
                abort(404)
            if int(ord_row["user_id"]) != uid and not self._is_staff():
                abort(403)

        neg_id = NegotiationModel(self.db).create(
            {
                "user_id": uid,
                "product_id": product_id,
                "order_id": order_id,
                "subject": subject,
                "proposed_price_npr": proposed_price,
                "offer_status": "open",
            }
        )
        NegotiationMessageModel(self.db).create(
            {
                "negotiation_id": neg_id,
                "sender_id": uid,
                "sender_role": self.current_user["role_name"],
                "message": message,
                "proposed_price_npr": proposed_price,
            }
        )
        self.log_activity(
            action="NEGOTIATION_STARTED",
            details=f"Started negotiation thread #{neg_id}: {subject}.",
            entity_type="negotiation",
            entity_id=neg_id,
        )
        self.flash_success("Your enquiry and offer have been sent to JewelNest staff.")
        return self.redirect_to("negotiations.view_thread", negotiation_id=neg_id)

    def view_thread(self, negotiation_id: int):
        uid = int(self.current_user["id"])
        model = NegotiationModel(self.db)
        thread = model.find_detail(negotiation_id)
        if not thread:
            abort(404)
        if not self._is_staff() and int(thread["user_id"]) != uid:
            abort(403)

        threads = model.list_all_for_staff() if self._is_staff() else model.list_for_user(uid)
        messages = NegotiationMessageModel(self.db).list_for_thread(negotiation_id)
        products = ProductModel(self.db).find_all(order_by="name", limit=50)
        orders = OrderModel(self.db).list_for_user(uid)
        return self.render(
            "negotiations.html",
            threads=threads,
            active_thread=thread,
            messages=messages,
            products=products,
            orders=orders,
            is_staff=self._is_staff(),
        )

    def post_message(self, negotiation_id: int):
        uid = int(self.current_user["id"])
        model = NegotiationModel(self.db)
        thread = model.find_detail(negotiation_id)
        if not thread:
            abort(404)
        is_staff = self._is_staff()
        if not is_staff and int(thread["user_id"]) != uid:
            abort(403)

        message = (request.form.get("message") or "").strip()
        if len(message) < 2:
            self.flash_error("Message cannot be empty.")
            return self.redirect_to("negotiations.view_thread", negotiation_id=negotiation_id), 400

        proposed_raw = (request.form.get("proposed_price_npr") or "").strip()
        proposed_price: float | None = None
        if proposed_raw:
            try:
                proposed_price = round(float(proposed_raw), 2)
                if proposed_price <= 0:
                    raise ValueError
            except ValueError:
                self.flash_error("Proposed price must be a positive NPR amount.")
                return self.redirect_to("negotiations.view_thread", negotiation_id=negotiation_id), 400

        new_status = thread["offer_status"]
        if is_staff:
            requested_status = (request.form.get("offer_status") or "").strip().lower()
            if requested_status in {"open", "countered", "accepted", "declined"}:
                new_status = requested_status
            update_data = {
                "offer_status": new_status,
                "assigned_staff_id": uid,
            }
            if proposed_price is not None:
                update_data["proposed_price_npr"] = proposed_price
            model.update(negotiation_id, update_data)
            self.notify_user(
                user_id=int(thread["user_id"]),
                event_type="negotiation_reply",
                title=f"Reply on enquiry: {thread['subject']}",
                message=f"Staff replied ({new_status}): {message[:120]}",
            )
        elif proposed_price is not None:
            model.update(negotiation_id, {"proposed_price_npr": proposed_price, "offer_status": "open"})

        NegotiationMessageModel(self.db).create(
            {
                "negotiation_id": negotiation_id,
                "sender_id": uid,
                "sender_role": self.current_user["role_name"],
                "message": message,
                "proposed_price_npr": proposed_price,
            }
        )
        self.log_activity(
            action="NEGOTIATION_MESSAGE",
            details=f"Posted message on negotiation #{negotiation_id}.",
            entity_type="negotiation",
            entity_id=negotiation_id,
        )
        self.flash_success("Message sent.")
        return self.redirect_to("negotiations.view_thread", negotiation_id=negotiation_id)


_controller = NegotiationController()


@negotiation_bp.route("/negotiations", methods=["GET"])
@login_required
def list_threads():
    return _controller.list_threads()


@negotiation_bp.route("/negotiations/start", methods=["POST"])
@login_required
def start_thread():
    return _controller.start_thread()


@negotiation_bp.route("/negotiations/<int:negotiation_id>", methods=["GET"])
@login_required
def view_thread(negotiation_id: int):
    return _controller.view_thread(negotiation_id)


@negotiation_bp.route("/negotiations/<int:negotiation_id>/message", methods=["POST"])
@login_required
def post_message(negotiation_id: int):
    return _controller.post_message(negotiation_id)


@negotiation_bp.route("/staff/negotiations", methods=["GET"])
@login_required
@role_required("admin", "manager", "shop_staff")
def staff_threads():
    return _controller.list_threads()
