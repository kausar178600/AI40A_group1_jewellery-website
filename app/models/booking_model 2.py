"""Wedding jewellery consultation booking model (Sprint 4)."""

from __future__ import annotations

import secrets
from typing import Any

from app.models.base_model import BaseModel


class WeddingBookingModel(BaseModel):
    """Customer wedding consultation appointments and staff scheduling decisions."""

    table_name = "wedding_bookings"
    allowed_columns = frozenset(
        {
            "booking_reference",
            "user_id",
            "preferred_date",
            "preferred_time",
            "contact_name",
            "contact_phone",
            "wedding_interests",
            "selected_product_ids",
            "notes",
            "status",
            "staff_note",
            "handled_by",
        }
    )

    def generate_reference(self) -> str:
        for _ in range(20):
            ref = f"BKG-{secrets.token_hex(3).upper()}"
            if not self.find_by_field("booking_reference", ref):
                return ref
        return f"BKG-{secrets.token_hex(4).upper()}"

    def find_by_reference(self, ref: str) -> dict[str, Any] | None:
        sql = (
            "SELECT wb.*, u.full_name AS customer_name, u.email AS customer_email "
            "FROM wedding_bookings wb "
            "JOIN users u ON u.id = wb.user_id "
            "WHERE wb.booking_reference = %s LIMIT 1"
        )
        return self.db.query_one(sql, (ref.strip(),))

    def list_for_user(self, user_id: int) -> list[dict[str, Any]]:
        sql = (
            "SELECT * FROM wedding_bookings WHERE user_id = %s "
            "ORDER BY preferred_date DESC, created_at DESC"
        )
        return self.db.query_all(sql, (user_id,))

    def list_all_for_staff(self) -> list[dict[str, Any]]:
        sql = (
            "SELECT wb.*, u.full_name AS customer_name, u.email AS customer_email "
            "FROM wedding_bookings wb "
            "JOIN users u ON u.id = wb.user_id "
            "ORDER BY FIELD(wb.status, 'pending', 'rescheduled', 'accepted', 'completed', 'declined'), wb.preferred_date ASC"
        )
        return self.db.query_all(sql)
