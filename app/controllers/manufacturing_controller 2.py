"""Manufacturing progress milestone blueprint and controller (Sprint 4)."""

from __future__ import annotations

from datetime import datetime, timezone

from flask import Blueprint, abort, request

from app.controllers.base_controller import BaseController
from app.models.custom_design_model import CustomDesignModel
from app.models.manufacturing_model import ManufacturingMilestoneModel
from app.models.order_model import OrderModel
from app.services.security import login_required, role_required

manufacturing_bp = Blueprint("manufacturing", __name__)

WORKSHOP_ROLES = {"admin", "manager", "workshop_staff"}


class ManufacturingController(BaseController):
    """Workshop milestone creation and customer-owned manufacturing progress timelines."""

    def _is_workshop_staff(self) -> bool:
        return (self.current_user.get("role_name") or "").lower() in WORKSHOP_ROLES

    def view_progress(self):
        uid = int(self.current_user["id"])
        is_staff = self._is_workshop_staff()
        m_model = ManufacturingMilestoneModel(self.db)
        milestones = m_model.list_all_for_staff() if is_staff else m_model.list_customer_timelines(uid)
        orders = OrderModel(self.db).list_all_for_staff() if is_staff else OrderModel(self.db).list_for_user(uid)
        custom_requests = (
            CustomDesignModel(self.db).list_all_for_staff()
            if is_staff
            else CustomDesignModel(self.db).list_for_user(uid)
        )
        return self.render(
            "manufacturing.html",
            milestones=milestones,
            orders=orders,
            custom_requests=custom_requests,
            is_staff=is_staff,
        )

    def record_milestone(self):
        target_type = (request.form.get("target_type") or "").strip().lower()
        target_id_raw = (request.form.get("target_id") or "").strip()
        stage = (request.form.get("milestone_stage") or "").strip()
        status = (request.form.get("status") or "").strip().lower()
        note = (request.form.get("note") or "").strip()[:1000]

        if target_type not in {"order", "custom"} or not target_id_raw.isdigit():
            self.flash_error("Select a valid order or custom design request.")
            return self.redirect_to("manufacturing.staff_manufacturing"), 400
        if len(stage) < 2 or len(stage) > 100:
            self.flash_error("Milestone stage name must be 2 to 100 characters.")
            return self.redirect_to("manufacturing.staff_manufacturing"), 400
        if status not in {"pending", "in_progress", "ready", "cancelled"}:
            self.flash_error("Invalid milestone status.")
            return self.redirect_to("manufacturing.staff_manufacturing"), 400

        target_id = int(target_id_raw)
        order_id = None
        custom_request_id = None
        notify_uid = None
        ref_label = ""

        if target_type == "order":
            order = OrderModel(self.db).find_by_id(target_id)
            if not order:
                abort(404)
            order_id = target_id
            notify_uid = int(order["user_id"])
            ref_label = order["order_reference"]
        else:
            custom = CustomDesignModel(self.db).find_by_id(target_id)
            if not custom:
                abort(404)
            custom_request_id = target_id
            notify_uid = int(custom["user_id"])
            ref_label = custom["request_reference"]

        now_str = datetime.now(timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%d %H:%M:%S")
        mid = ManufacturingMilestoneModel(self.db).create(
            {
                "order_id": order_id,
                "custom_request_id": custom_request_id,
                "milestone_stage": stage,
                "status": status,
                "note": note,
                "recorded_by": int(self.current_user["id"]),
                "recorded_at": now_str,
            }
        )
        if notify_uid:
            self.notify_user(
                user_id=notify_uid,
                event_type="manufacturing_milestone",
                title=f"Crafting update for {ref_label}",
                message=f"Milestone '{stage}' is now {status.replace('_', ' ')}.",
            )
        self.log_activity(
            action="MANUFACTURING_MILESTONE_RECORDED",
            details=f"Recorded milestone '{stage}' ({status}) for {ref_label}.",
            entity_type="manufacturing_milestone",
            entity_id=mid,
        )
        self.flash_success(f"Manufacturing milestone recorded for {ref_label}.")
        return self.redirect_to("manufacturing.staff_manufacturing")


_controller = ManufacturingController()


@manufacturing_bp.route("/manufacturing", methods=["GET"])
@login_required
def customer_progress():
    return _controller.view_progress()


@manufacturing_bp.route("/staff/manufacturing", methods=["GET"])
@login_required
@role_required("admin", "manager", "workshop_staff")
def staff_manufacturing():
    return _controller.view_progress()


@manufacturing_bp.route("/staff/manufacturing/milestone", methods=["POST"])
@login_required
@role_required("admin", "manager", "workshop_staff")
def record_milestone():
    return _controller.record_milestone()
