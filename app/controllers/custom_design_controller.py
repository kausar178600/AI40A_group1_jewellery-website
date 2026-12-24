"""Custom jewellery design request blueprint and controller (Sprint 3)."""

from __future__ import annotations

from pathlib import Path

from flask import Blueprint, abort, current_app, request

from app.controllers.base_controller import BaseController
from app.models.custom_design_model import CustomDesignModel
from app.models.manufacturing_model import ManufacturingMilestoneModel
from app.services.security import login_required, role_required
from app.services.upload_service import UploadService

custom_design_bp = Blueprint("custom_design", __name__)

STAFF_ROLES = {"admin", "manager", "shop_staff", "workshop_staff"}


class CustomDesignController(BaseController):
    """Customer bespoke design submission, staff quotation, and customer approval."""

    def _is_staff(self) -> bool:
        return (self.current_user.get("role_name") or "").lower() in STAFF_ROLES

    def list_requests(self):
        uid = int(self.current_user["id"])
        model = CustomDesignModel(self.db)
        requests_list = model.list_all_for_staff() if self._is_staff() else model.list_for_user(uid)
        return self.render(
            "custom_design.html",
            requests_list=requests_list,
            selected=None,
            milestones=[],
            is_staff=self._is_staff(),
        )

    def submit_request(self):
        uid = int(self.current_user["id"])
        jewellery_type = (request.form.get("jewellery_type") or "").strip()
        metal_type = (request.form.get("metal_type") or "").strip()
        purity_code = (request.form.get("purity_code") or "").strip()
        target_size = (request.form.get("target_size") or "").strip()
        design_preferences = (request.form.get("design_preferences") or "").strip()

        if not jewellery_type or not metal_type or not purity_code or len(design_preferences) < 10:
            self.flash_error("Please fill jewellery type, metal, purity, and design preferences (min 10 chars).")
            return self.redirect_to("custom_design.list_requests"), 400

        ref_image_url = None
        file_obj = request.files.get("reference_image")
        if file_obj and file_obj.filename:
            upload_root = Path(current_app.config["UPLOAD_FOLDER"]).parent
            uploader = UploadService(
                upload_dir=upload_root,
                allowed_extensions=current_app.config["ALLOWED_IMAGE_EXTENSIONS"],
                max_bytes=int(current_app.config["MAX_CONTENT_LENGTH"]),
            )
            try:
                ref_image_url = uploader.save_image(
                    file_storage=file_obj,
                    subfolder="custom_designs",
                    prefix=f"cust_{uid}",
                    static_base_url="/static/uploads",
                )
            except ValueError as exc:
                self.flash_error(str(exc))
                return self.redirect_to("custom_design.list_requests"), 400

        model = CustomDesignModel(self.db)
        ref = model.generate_reference()
        req_id = model.create(
            {
                "request_reference": ref,
                "user_id": uid,
                "jewellery_type": jewellery_type[:80],
                "metal_type": metal_type[:60],
                "purity_code": purity_code[:30],
                "target_size": target_size[:80],
                "design_preferences": design_preferences,
                "reference_image_url": ref_image_url,
                "status": "submitted",
                "feasibility_note": "",
                "customer_decision_note": "",
            }
        )
        self.notify_user(
            user_id=uid,
            event_type="custom_design_submitted",
            title=f"Custom design {ref} submitted",
            message="Your bespoke design preferences have been received for staff feasibility review.",
        )
        self.log_activity(
            action="CUSTOM_DESIGN_SUBMITTED",
            details=f"Submitted custom jewellery design {ref}.",
            entity_type="custom_design",
            entity_id=req_id,
        )
        self.flash_success(f"Custom design request {ref} submitted.")
        return self.redirect_to("custom_design.view_request", request_reference=ref)

    def view_request(self, request_reference: str):
        uid = int(self.current_user["id"])
        model = CustomDesignModel(self.db)
        item = model.find_by_reference(request_reference)
        if not item:
            abort(404)
        if not self._is_staff() and int(item["user_id"]) != uid:
            abort(403)

        requests_list = model.list_all_for_staff() if self._is_staff() else model.list_for_user(uid)
        milestones = ManufacturingMilestoneModel(self.db).list_for_custom_request(int(item["id"]))
        return self.render(
            "custom_design.html",
            requests_list=requests_list,
            selected=item,
            milestones=milestones,
            is_staff=self._is_staff(),
        )

    def staff_review(self, request_reference: str):
        model = CustomDesignModel(self.db)
        item = model.find_by_reference(request_reference)
        if not item:
            abort(404)

        status = (request.form.get("status") or "").strip().lower()
        if status not in {"feasible", "not_feasible", "quoted", "in_production", "completed"}:
            self.flash_error("Invalid review status.")
            return self.redirect_to("custom_design.view_request", request_reference=request_reference), 400

        quote_raw = (request.form.get("estimated_quote_npr") or "").strip()
        quote_val = item.get("estimated_quote_npr")
        if quote_raw:
            try:
                quote_val = round(float(quote_raw), 2)
                if quote_val <= 0:
                    raise ValueError
            except ValueError:
                self.flash_error("Estimated quotation must be a positive NPR amount.")
                return self.redirect_to("custom_design.view_request", request_reference=request_reference), 400

        feasibility_note = (request.form.get("feasibility_note") or "").strip()[:1000]
        model.update(
            int(item["id"]),
            {
                "status": status,
                "feasibility_note": feasibility_note,
                "estimated_quote_npr": quote_val,
                "reviewed_by": int(self.current_user["id"]),
            },
        )
        self.notify_user(
            user_id=int(item["user_id"]),
            event_type="custom_design_reviewed",
            title=f"Custom design {request_reference} updated",
            message=f"Staff updated status to '{status.replace('_', ' ')}'.",
        )
        self.log_activity(
            action="CUSTOM_DESIGN_REVIEWED",
            details=f"Reviewed custom design {request_reference} ({status}).",
            entity_type="custom_design",
            entity_id=int(item["id"]),
        )
        self.flash_success(f"Updated custom design {request_reference}.")
        return self.redirect_to("custom_design.view_request", request_reference=request_reference)

    def customer_decision(self, request_reference: str):
        uid = int(self.current_user["id"])
        model = CustomDesignModel(self.db)
        item = model.find_by_reference(request_reference)
        if not item:
            abort(404)
        if int(item["user_id"]) != uid:
            abort(403)

        decision = (request.form.get("decision") or "").strip().lower()
        if decision not in {"approved", "changes_requested"}:
            self.flash_error("Invalid customer decision.")
            return self.redirect_to("custom_design.view_request", request_reference=request_reference), 400

        note = (request.form.get("customer_decision_note") or "").strip()[:1000]
        model.update(
            int(item["id"]),
            {"status": decision, "customer_decision_note": note},
        )
        self.log_activity(
            action="CUSTOM_DESIGN_CUSTOMER_DECISION",
            details=f"Customer marked {request_reference} as {decision}.",
            entity_type="custom_design",
            entity_id=int(item["id"]),
        )
        self.flash_success(f"Recorded your response ({decision.replace('_', ' ')}).")
        return self.redirect_to("custom_design.view_request", request_reference=request_reference)


_controller = CustomDesignController()


@custom_design_bp.route("/custom-design", methods=["GET"])
@login_required
def list_requests():
    return _controller.list_requests()


@custom_design_bp.route("/custom-design/submit", methods=["POST"])
@login_required
def submit_request():
    return _controller.submit_request()


@custom_design_bp.route("/custom-design/<request_reference>", methods=["GET"])
@login_required
def view_request(request_reference: str):
    return _controller.view_request(request_reference)


@custom_design_bp.route("/custom-design/<request_reference>/decision", methods=["POST"])
@login_required
def customer_decision(request_reference: str):
    return _controller.customer_decision(request_reference)


@custom_design_bp.route("/staff/custom-design", methods=["GET"])
@login_required
@role_required("admin", "manager", "shop_staff", "workshop_staff")
def staff_requests():
    return _controller.list_requests()


@custom_design_bp.route("/staff/custom-design/<request_reference>/review", methods=["POST"])
@login_required
@role_required("admin", "manager", "shop_staff", "workshop_staff")
def staff_review(request_reference: str):
    return _controller.staff_review(request_reference)
