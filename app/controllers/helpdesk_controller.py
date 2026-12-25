"""Help-desk and after-sales support blueprint and controller (Sprint 4)."""

from __future__ import annotations

from pathlib import Path

from flask import Blueprint, abort, current_app, request

from app.controllers.base_controller import BaseController
from app.models.helpdesk_model import HelpdeskMessageModel, HelpdeskTicketModel
from app.services.security import login_required, role_required
from app.services.upload_service import UploadService

helpdesk_bp = Blueprint("helpdesk", __name__)

STAFF_ROLES = {"admin", "manager", "shop_staff"}


class HelpdeskController(BaseController):
    """Customer support ticket submission and staff assignment/resolution."""

    def _is_staff(self) -> bool:
        return (self.current_user.get("role_name") or "").lower() in STAFF_ROLES

    def list_tickets(self):
        uid = int(self.current_user["id"])
        is_staff = self._is_staff()
        model = HelpdeskTicketModel(self.db)
        tickets = model.list_all_for_staff() if is_staff else model.list_for_user(uid)
        return self.render(
            "helpdesk.html",
            tickets=tickets,
            active_ticket=None,
            messages=[],
            is_staff=is_staff,
        )

    def submit_ticket(self):
        uid = int(self.current_user["id"])
        request_type = (request.form.get("request_type") or "").strip()
        order_ref = (request.form.get("order_reference") or "").strip()[:40]
        subject = (request.form.get("subject") or "").strip()
        description = (request.form.get("description") or "").strip()

        if not request_type or len(subject) < 3 or len(description) < 10:
            self.flash_error("Please enter request type, subject, and issue description (min 10 chars).")
            return self.redirect_to("helpdesk.list_tickets"), 400

        attachment_url = None
        file_obj = request.files.get("attachment")
        if file_obj and file_obj.filename:
            upload_root = Path(current_app.config["UPLOAD_FOLDER"]).parent
            uploader = UploadService(
                upload_dir=upload_root,
                allowed_extensions=current_app.config["ALLOWED_IMAGE_EXTENSIONS"],
                max_bytes=int(current_app.config["MAX_CONTENT_LENGTH"]),
            )
            try:
                attachment_url = uploader.save_image(
                    file_storage=file_obj,
                    subfolder="helpdesk",
                    prefix=f"hlp_{uid}",
                    static_base_url="/static/uploads",
                )
            except ValueError as exc:
                self.flash_error(str(exc))
                return self.redirect_to("helpdesk.list_tickets"), 400

        model = HelpdeskTicketModel(self.db)
        ref = model.generate_reference()
        ticket_id = model.create(
            {
                "ticket_reference": ref,
                "user_id": uid,
                "order_reference": order_ref,
                "request_type": request_type[:80],
                "subject": subject[:180],
                "description": description,
                "attachment_url": attachment_url,
                "status": "open",
            }
        )
        HelpdeskMessageModel(self.db).create(
            {
                "ticket_id": ticket_id,
                "sender_id": uid,
                "sender_role": self.current_user["role_name"],
                "message": description,
            }
        )
        self.notify_user(
            user_id=uid,
            event_type="helpdesk_opened",
            title=f"Support ticket {ref} opened",
            message=f"We received your request '{subject}' and will respond shortly.",
        )
        self.log_activity(
            action="HELPDESK_TICKET_CREATED",
            details=f"Opened support ticket {ref}.",
            entity_type="helpdesk_ticket",
            entity_id=ticket_id,
        )
        self.flash_success(f"Support case {ref} created.")
        return self.redirect_to("helpdesk.view_ticket", ticket_reference=ref)

    def view_ticket(self, ticket_reference: str):
        uid = int(self.current_user["id"])
        is_staff = self._is_staff()
        model = HelpdeskTicketModel(self.db)
        ticket = model.find_by_reference(ticket_reference)
        if not ticket:
            abort(404)
        if not is_staff and int(ticket["user_id"]) != uid:
            abort(403)

        tickets = model.list_all_for_staff() if is_staff else model.list_for_user(uid)
        messages = HelpdeskMessageModel(self.db).list_for_ticket(int(ticket["id"]))
        return self.render(
            "helpdesk.html",
            tickets=tickets,
            active_ticket=ticket,
            messages=messages,
            is_staff=is_staff,
        )

    def reply_or_update(self, ticket_reference: str):
        uid = int(self.current_user["id"])
        is_staff = self._is_staff()
        model = HelpdeskTicketModel(self.db)
        ticket = model.find_by_reference(ticket_reference)
        if not ticket:
            abort(404)
        if not is_staff and int(ticket["user_id"]) != uid:
            abort(403)

        message = (request.form.get("message") or "").strip()
        new_status = (request.form.get("status") or "").strip().lower()

        if message:
            HelpdeskMessageModel(self.db).create(
                {
                    "ticket_id": int(ticket["id"]),
                    "sender_id": uid,
                    "sender_role": self.current_user["role_name"],
                    "message": message,
                }
            )

        if is_staff:
            update_data: dict = {"assigned_to": uid}
            if new_status in {"open", "assigned", "in_progress", "resolved", "closed"}:
                update_data["status"] = new_status
            model.update(int(ticket["id"]), update_data)
            self.notify_user(
                user_id=int(ticket["user_id"]),
                event_type="helpdesk_reply",
                title=f"Support ticket {ticket_reference} updated",
                message=f"Status: {update_data.get('status', ticket['status'])}. {message[:100]}",
            )
        elif not message:
            self.flash_error("Enter a reply message.")
            return self.redirect_to("helpdesk.view_ticket", ticket_reference=ticket_reference), 400

        self.log_activity(
            action="HELPDESK_TICKET_UPDATED",
            details=f"Updated support case {ticket_reference}.",
            entity_type="helpdesk_ticket",
            entity_id=int(ticket["id"]),
        )
        self.flash_success(f"Support case {ticket_reference} updated.")
        return self.redirect_to("helpdesk.view_ticket", ticket_reference=ticket_reference)


_controller = HelpdeskController()


@helpdesk_bp.route("/helpdesk", methods=["GET"])
@login_required
def list_tickets():
    return _controller.list_tickets()


@helpdesk_bp.route("/helpdesk/submit", methods=["POST"])
@login_required
def submit_ticket():
    return _controller.submit_ticket()


@helpdesk_bp.route("/helpdesk/<ticket_reference>", methods=["GET"])
@login_required
def view_ticket(ticket_reference: str):
    return _controller.view_ticket(ticket_reference)


@helpdesk_bp.route("/helpdesk/<ticket_reference>/reply", methods=["POST"])
@login_required
def reply_ticket(ticket_reference: str):
    return _controller.reply_or_update(ticket_reference)


@helpdesk_bp.route("/staff/helpdesk", methods=["GET"])
@login_required
@role_required("admin", "manager", "shop_staff")
def staff_tickets():
    return _controller.list_tickets()
