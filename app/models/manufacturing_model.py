"""Manufacturing milestone progress tracking model (Sprint 4)."""

from __future__ import annotations

from typing import Any

from app.models.base_model import BaseModel


class ManufacturingMilestoneModel(BaseModel):
    """Workshop manufacturing milestones attributable to staff for orders or custom requests."""

    table_name = "manufacturing_milestones"
    allowed_columns = frozenset(
        {
            "order_id",
            "custom_request_id",
            "milestone_stage",
            "status",
            "note",
            "recorded_by",
            "recorded_at",
        }
    )

    def list_for_order(self, order_id: int) -> list[dict[str, Any]]:
        sql = (
            "SELECT mm.*, u.full_name AS staff_name "
            "FROM manufacturing_milestones mm "
            "JOIN users u ON u.id = mm.recorded_by "
            "WHERE mm.order_id = %s "
            "ORDER BY mm.recorded_at DESC, mm.id DESC"
        )
        return self.db.query_all(sql, (order_id,))

    def list_for_custom_request(self, custom_request_id: int) -> list[dict[str, Any]]:
        sql = (
            "SELECT mm.*, u.full_name AS staff_name "
            "FROM manufacturing_milestones mm "
            "JOIN users u ON u.id = mm.recorded_by "
            "WHERE mm.custom_request_id = %s "
            "ORDER BY mm.recorded_at DESC, mm.id DESC"
        )
        return self.db.query_all(sql, (custom_request_id,))

    def list_customer_timelines(self, user_id: int) -> list[dict[str, Any]]:
        sql = (
            "SELECT mm.*, u.full_name AS staff_name, "
            "o.order_reference, cdr.request_reference AS custom_reference "
            "FROM manufacturing_milestones mm "
            "JOIN users u ON u.id = mm.recorded_by "
            "LEFT JOIN orders o ON o.id = mm.order_id "
            "LEFT JOIN custom_design_requests cdr ON cdr.id = mm.custom_request_id "
            "WHERE o.user_id = %s OR cdr.user_id = %s "
            "ORDER BY mm.recorded_at DESC, mm.id DESC"
        )
        return self.db.query_all(sql, (user_id, user_id))

    def list_all_for_staff(self) -> list[dict[str, Any]]:
        sql = (
            "SELECT mm.*, u.full_name AS staff_name, "
            "o.order_reference, cdr.request_reference AS custom_reference "
            "FROM manufacturing_milestones mm "
            "JOIN users u ON u.id = mm.recorded_by "
            "LEFT JOIN orders o ON o.id = mm.order_id "
            "LEFT JOIN custom_design_requests cdr ON cdr.id = mm.custom_request_id "
            "ORDER BY mm.recorded_at DESC, mm.id DESC"
        )
        return self.db.query_all(sql)
