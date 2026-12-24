"""Customer notifications blueprint and controller (US-24)."""

from __future__ import annotations

from flask import Blueprint, abort, request

from app.controllers.base_controller import BaseController
from app.models.notification_model import NotificationModel
from app.services.security import login_required

notifications_bp = Blueprint("notifications", __name__)


class NotificationsController(BaseController):
    """Displays and manages customer-owned notifications."""

    def list_notifications(self):
        status_filter = (request.args.get("status") or "all").strip().lower()
        if status_filter not in {"all", "unread", "read"}:
            status_filter = "all"

        model = NotificationModel(self.db)
        uid = self.current_user["id"]
        items = model.list_for_user(uid, filter_status=status_filter)
        unread_count = model.count_unread(uid)

        return self.render(
            "notifications.html",
            notifications=items,
            status_filter=status_filter,
            unread_count=unread_count,
        )

    def mark_read(self, notification_id: int):
        model = NotificationModel(self.db)
        existing = model.find_by_id(notification_id)
        if not existing:
            abort(404)
        if int(existing["user_id"]) != int(self.current_user["id"]):
            abort(403)

        model.mark_read_owned(notification_id, self.current_user["id"])
        self.flash_success("Notification marked as read.")
        return self.redirect_to("notifications.list_notifications")

    def mark_all_read(self):
        model = NotificationModel(self.db)
        count = model.mark_all_read(self.current_user["id"])
        if count:
            self.flash_success(f"Marked {count} notification(s) as read.")
        else:
            self.flash_info("All notifications are already read.")
        return self.redirect_to("notifications.list_notifications")


_controller = NotificationsController()


@notifications_bp.route("/notifications", methods=["GET"])
@login_required
def list_notifications():
    return _controller.list_notifications()


@notifications_bp.route("/notifications/<int:notification_id>/read", methods=["POST"])
@login_required
def mark_read(notification_id: int):
    return _controller.mark_read(notification_id)


@notifications_bp.route("/notifications/read-all", methods=["POST"])
@login_required
def mark_all_read():
    return _controller.mark_all_read()
