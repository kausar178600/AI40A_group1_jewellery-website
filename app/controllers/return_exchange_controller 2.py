"""Return and exchange request blueprint and controller (Sprint 4)."""

from __future__ import annotations

from datetime import datetime, timezone

from flask import Blueprint, abort, request

from app.controllers.base_controller import BaseController
from app.models.order_model import OrderItemModel
from app.models.return_exchange_model import ReturnExchangeModel
from app.services.security import login_required, role_required

returns_bp = Blueprint("returns", __name__)

STAFF_ROLES = {"admin", "manager", "shop_staff"}


class ReturnExchangeController(BaseController):
    """Customer post-purchase return/exchange requests and staff review decisions."""

    def _is_staff(self) -> bool:
        return (self.current_user.get("role_name") or "").lower() in STAFF_ROLES

    def list_requests(self):
        uid = int(self.current_user["id"])
        is_staff = self._is_staff()
        model = ReturnExchangeModel(self.db)
        requests_list = model.list_all_for_staff() if is_staff else model.list_for_user(uid)
        eligible_items = model.list_eligible_order_items(uid)
        return self.render(
            "returns.html",
            requests_list=requests_list,
            eligible_items=eligible_items,
            is_staff=is_staff,
        )

    def submit_request(self):
        uid = int(self.current_user["id"])
        order_item_id_raw = (request.form.get("order_item_id") or "").strip()
        request_type = (request.form.get("request_type") or "").strip().lower()
        reason = (request.form.get("reason") or "").strip()
        details = (request.form.get("supporting_details") or "").strip()[:1500]

        if not order_item_id_raw.isdigit():
            self.flash_error("Select a valid purchased item.")
            return self.redirect_to("returns.list_requests"), 400
        if request_type not in {"return", "exchange"}:
            self.flash_error("Select Return or Exchange.")
            return self.redirect_to("returns.list_requests"), 400
        if len(reason) < 3 or len(reason) > 160:
            self.flash_error("Provide a clear reason (3 to 160 characters).")
            return self.redirect_to("returns.list_requests"), 400

        order_item_id = int(order_item_id_raw)
        item_row = OrderItemModel(self.db).find_by_id(order_item_id)
        if not item_row:
            abort(404)

        owned = OrderItemModel(self.db).find_owned_item(order_item_id, uid)
        if not owned:
            abort(403)
        if owned["order_status"] not in {"delivered", "dispatched", "ready"}:
            self.flash_error("Return or exchange requests are only available for ready or delivered orders.")
            return self.redirect_to("returns.list_requests"), 400

        model = ReturnExchangeModel(self.db)
        ref = model.generate_reference()
        req_id = model.create(
            {
                "request_reference": ref,
                "user_id": uid,
                "order_id": int(owned["order_id"]),
                "order_item_id": order_item_id,
                "request_type": request_type,
                "reason": reason,
                "supporting_details": details,
                "status": "pending",
                "decision_reason": "",
            }
        )
        self.notify_user(
            user_id=uid,
            event_type="return_submitted",
            title=f"{request_type.title()} request {ref} submitted",
            message=f"Your {request_type} request for {owned['product_name']} is pending staff review.",
        )
        self.log_activity(
            action="RETURN_EXCHANGE_SUBMITTED",
            details=f"Submitted {request_type} request {ref} for {owned['order_reference']}.",
            entity_type="return_exchange",
            entity_id=req_id,
        )
        self.flash_success(f"{request_type.title()} request {ref} submitted.")
        return self.redirect_to("returns.list_requests")

    def staff_review(self, request_reference: str):
        model = ReturnExchangeModel(self.db)
        item = model.find_by_reference(request_reference)
        if not item:
            abort(404)

        decision = (request.form.get("status") or "").strip().lower()
        decision_reason = (request.form.get("decision_reason") or "").strip()[:1000]
        if decision not in {"approved", "rejected"} or len(decision_reason) < 3:
            self.flash_error("Choose Approved or Rejected and record a decision reason.")
            return self.redirect_to("returns.staff_returns"), 400

        now_str = datetime.now(timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%d %H:%M:%S")
        model.update(
            int(item["id"]),
            {
                "status": decision,
                "decision_reason": decision_reason,
                "reviewed_by": int(self.current_user["id"]),
                "reviewed_at": now_str,
            },
        )
        self.notify_user(
            user_id=int(item["user_id"]),
            event_type="return_reviewed",
            title=f"Request {request_reference} {decision}",
            message=f"Staff decision: {decision.title()} — {decision_reason}",
        )
        self.log_activity(
            action="RETURN_EXCHANGE_REVIEWED",
            details=f"Marked return/exchange {request_reference} as {decision}.",
            entity_type="return_exchange",
            entity_id=int(item["id"]),
        )
        self.flash_success(f"Request {request_reference} {decision}.")
        return self.redirect_to("returns.staff_returns")


_controller = ReturnExchangeController()


@returns_bp.route("/returns", methods=["GET"])
@login_required
def list_requests():
    return _controller.list_requests()


@returns_bp.route("/returns/submit", methods=["POST"])
@login_required
def submit_request():
    return _controller.submit_request()


@returns_bp.route("/staff/returns", methods=["GET"])
@login_required
@role_required("admin", "manager", "shop_staff")
def staff_returns():
    return _controller.list_requests()


@returns_bp.route("/staff/returns/<request_reference>/review", methods=["POST"])
@login_required
@role_required("admin", "manager", "shop_staff")
def staff_review(request_reference: str):
    return _controller.staff_review(request_reference)
