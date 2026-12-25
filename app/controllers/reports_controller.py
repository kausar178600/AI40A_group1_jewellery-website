"""Manager reports and analytics blueprint and controller (Sprint 5)."""

from __future__ import annotations

import csv
import io
from datetime import date, datetime, timedelta

from flask import Blueprint, Response, request

from app.controllers.base_controller import BaseController
from app.models.reports_model import ReportsModel
from app.services.security import login_required, role_required

reports_bp = Blueprint("reports", __name__)


def _validated_date_range() -> tuple[str, str]:
    today = date.today()
    default_start = (today - timedelta(days=30)).isoformat()
    default_end = today.isoformat()
    start_raw = (request.args.get("start_date") or default_start).strip()
    end_raw = (request.args.get("end_date") or default_end).strip()
    try:
        s_dt = datetime.strptime(start_raw, "%Y-%m-%d").date()
        e_dt = datetime.strptime(end_raw, "%Y-%m-%d").date()
        if s_dt > e_dt:
            return end_raw, start_raw
        return start_raw, end_raw
    except ValueError:
        return default_start, default_end


class ReportsController(BaseController):
    """Date-range management reports with reconcilable rows and CSV export."""

    def view_reports(self):
        start_date, end_date = _validated_date_range()
        report = ReportsModel(self.db).generate_report(start_date, end_date)
        return self.render("reports.html", report=report)

    def export_csv(self):
        start_date, end_date = _validated_date_range()
        report = ReportsModel(self.db).generate_report(start_date, end_date)

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["JewelNest Management Report", f"{start_date} to {end_date}"])
        writer.writerow([])
        writer.writerow(["Order Reference", "Customer", "Status", "Indicative Total (NPR)", "Confirmed Price (NPR)", "Created At"])
        for o in report["orders"]:
            writer.writerow([
                o["order_reference"],
                o["customer_name"],
                o["status"],
                o["total_indicative_npr"],
                o["confirmed_price_npr"] or "",
                o["created_at"],
            ])
        writer.writerow([])
        writer.writerow(["Inventory SKU", "Product", "Previous Qty", "New Qty", "Delta", "Reason", "Staff", "Timestamp"])
        for m in report["inventory_movements"]:
            writer.writerow([
                m["sku"],
                m["product_name"],
                m["previous_quantity"],
                m["new_quantity"],
                m["change_delta"],
                m["reason"],
                m["staff_name"],
                m["created_at"],
            ])

        self.log_activity(
            action="REPORT_EXPORTED_CSV",
            details=f"Exported management report CSV for {start_date}..{end_date}.",
            entity_type="report",
        )
        return Response(
            output.getvalue(),
            mimetype="text/csv",
            headers={"Content-Disposition": f"attachment; filename=jewelnest_report_{start_date}_to_{end_date}.csv"},
        )


_controller = ReportsController()


@reports_bp.route("/admin/reports", methods=["GET"])
@login_required
@role_required("admin", "manager")
def view_reports():
    return _controller.view_reports()


@reports_bp.route("/admin/reports/export.csv", methods=["GET"])
@login_required
@role_required("admin", "manager")
def export_csv():
    return _controller.export_csv()
