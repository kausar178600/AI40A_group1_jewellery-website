"""Manager reports & analytics model (Sprint 5)."""

from __future__ import annotations

from typing import Any

from app.services.database import Database


class ReportsModel:
    """Date-range reconcilable summaries for orders, enquiries, and inventory."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def generate_report(self, start_date: str, end_date: str) -> dict[str, Any]:
        start_ts = f"{start_date} 00:00:00"
        end_ts = f"{end_date} 23:59:59"

        order_summary = self.db.query_one(
            "SELECT COUNT(*) AS order_count, "
            "COALESCE(SUM(total_indicative_npr), 0) AS total_indicative_npr, "
            "COALESCE(SUM(confirmed_price_npr), 0) AS total_confirmed_npr "
            "FROM orders WHERE created_at BETWEEN %s AND %s",
            (start_ts, end_ts),
        )
        orders = self.db.query_all(
            "SELECT o.order_reference, o.status, o.total_indicative_npr, o.confirmed_price_npr, "
            "o.created_at, u.full_name AS customer_name "
            "FROM orders o JOIN users u ON u.id = o.user_id "
            "WHERE o.created_at BETWEEN %s AND %s ORDER BY o.created_at DESC",
            (start_ts, end_ts),
        )
        enquiry_summary = self.db.query_one(
            "SELECT COUNT(*) AS negotiation_count, "
            "SUM(CASE WHEN offer_status = 'accepted' THEN 1 ELSE 0 END) AS accepted_count "
            "FROM negotiations WHERE created_at BETWEEN %s AND %s",
            (start_ts, end_ts),
        )
        booking_count_row = self.db.query_one(
            "SELECT COUNT(*) AS booking_count FROM wedding_bookings WHERE created_at BETWEEN %s AND %s",
            (start_ts, end_ts),
        )
        inventory_summary = self.db.query_one(
            "SELECT COUNT(*) AS active_products, "
            "COALESCE(SUM(stock_quantity), 0) AS total_units, "
            "SUM(CASE WHEN stock_quantity <= low_stock_threshold AND stock_quantity > 0 THEN 1 ELSE 0 END) AS low_stock_count, "
            "SUM(CASE WHEN stock_quantity <= 0 THEN 1 ELSE 0 END) AS out_of_stock_count "
            "FROM products WHERE is_active = 1"
        )
        inventory_movements = self.db.query_all(
            "SELECT il.*, p.sku, p.name AS product_name, u.full_name AS staff_name "
            "FROM inventory_logs il "
            "JOIN products p ON p.id = il.product_id "
            "JOIN users u ON u.id = il.staff_id "
            "WHERE il.created_at BETWEEN %s AND %s ORDER BY il.created_at DESC",
            (start_ts, end_ts),
        )
        return {
            "start_date": start_date,
            "end_date": end_date,
            "order_summary": order_summary or {},
            "orders": orders,
            "enquiry_summary": enquiry_summary or {},
            "booking_count": int(booking_count_row["booking_count"]) if booking_count_row else 0,
            "inventory_summary": inventory_summary or {},
            "inventory_movements": inventory_movements,
        }
