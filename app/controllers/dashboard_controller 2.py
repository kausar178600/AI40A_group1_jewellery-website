"""Manager & Admin dashboard blueprint and controller (Sprint 5)."""

from __future__ import annotations

from flask import Blueprint

from app.controllers.base_controller import BaseController
from app.models.dashboard_model import DashboardModel
from app.services.security import login_required, role_required

dashboard_bp = Blueprint("dashboard", __name__)


class DashboardController(BaseController):
    """Summary dashboard showing live counts across orders, enquiries, bookings, and stock."""

    def view_dashboard(self):
        metrics = DashboardModel(self.db).get_summary_metrics()
        return self.render("dashboard.html", metrics=metrics)


_controller = DashboardController()


@dashboard_bp.route("/admin/dashboard", methods=["GET"])
@login_required
@role_required("admin", "manager")
def view_dashboard():
    return _controller.view_dashboard()
