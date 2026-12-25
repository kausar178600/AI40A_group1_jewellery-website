"""Manager & admin dashboard summary model (Sprint 5)."""

from __future__ import annotations

from typing import Any

from app.services.database import Database


class DashboardModel:
    """Aggregates real-time shop summary counts from MySQL tables."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def _scalar(self, sql: str, params: tuple = ()) -> int:
        row = self.db.query_one(sql, params)
        return int(list(row.values())[0]) if row else 0

    def get_summary_metrics(self) -> dict[str, Any]:
        return {
            "total_orders": self._scalar("SELECT COUNT(*) FROM orders"),
            "pending_orders": self._scalar("SELECT COUNT(*) FROM orders WHERE status = 'pending'"),
            "open_negotiations": self._scalar(
                "SELECT COUNT(*) FROM negotiations WHERE offer_status IN ('open', 'countered')"
            ),
            "pending_bookings": self._scalar(
                "SELECT COUNT(*) FROM wedding_bookings WHERE status = 'pending'"
            ),
            "total_bookings": self._scalar("SELECT COUNT(*) FROM wedding_bookings"),
            "custom_designs_open": self._scalar(
                "SELECT COUNT(*) FROM custom_design_requests WHERE status IN ('submitted', 'quoted', 'changes_requested')"
            ),
            "active_products": self._scalar("SELECT COUNT(*) FROM products WHERE is_active = 1"),
            "low_stock_products": self._scalar(
                "SELECT COUNT(*) FROM products WHERE is_active = 1 AND stock_quantity > 0 AND stock_quantity <= low_stock_threshold"
            ),
            "out_of_stock_products": self._scalar(
                "SELECT COUNT(*) FROM products WHERE is_active = 1 AND (stock_quantity <= 0 OR availability_status = 'Out of Stock')"
            ),
            "open_helpdesk": self._scalar(
                "SELECT COUNT(*) FROM helpdesk_tickets WHERE status IN ('open', 'assigned', 'in_progress')"
            ),
            "pending_returns": self._scalar(
                "SELECT COUNT(*) FROM return_exchange_requests WHERE status = 'pending'"
            ),
            "pending_reviews": self._scalar(
                "SELECT COUNT(*) FROM reviews WHERE moderation_status = 'pending'"
            ),
            "total_customers": self._scalar(
                "SELECT COUNT(*) FROM users u JOIN roles r ON r.id = u.role_id WHERE r.name = 'customer'"
            ),
        }
