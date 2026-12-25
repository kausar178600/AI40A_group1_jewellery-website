"""Custom jewellery design request model (Sprint 3)."""

from __future__ import annotations

import secrets
from typing import Any

from app.models.base_model import BaseModel


class CustomDesignModel(BaseModel):
    """Bespoke jewellery design requests, feasibility reviews, quotations, and customer approvals."""

    table_name = "custom_design_requests"
    allowed_columns = frozenset(
        {
            "request_reference",
            "user_id",
            "jewellery_type",
            "metal_type",
            "purity_code",
            "target_size",
            "design_preferences",
            "reference_image_url",
            "status",
            "feasibility_note",
            "estimated_quote_npr",
            "reviewed_by",
            "customer_decision_note",
        }
    )

    def generate_reference(self) -> str:
        for _ in range(20):
            ref = f"CUSDES-{secrets.token_hex(3).upper()}"
            if not self.find_by_field("request_reference", ref):
                return ref
        return f"CUSDES-{secrets.token_hex(4).upper()}"

    def find_by_reference(self, ref: str) -> dict[str, Any] | None:
        sql = (
            "SELECT cdr.*, u.full_name AS customer_name, u.email AS customer_email, "
            "ru.full_name AS reviewer_name "
            "FROM custom_design_requests cdr "
            "JOIN users u ON u.id = cdr.user_id "
            "LEFT JOIN users ru ON ru.id = cdr.reviewed_by "
            "WHERE cdr.request_reference = %s LIMIT 1"
        )
        return self.db.query_one(sql, (ref.strip(),))

    def list_for_user(self, user_id: int) -> list[dict[str, Any]]:
        sql = (
            "SELECT * FROM custom_design_requests WHERE user_id = %s "
            "ORDER BY created_at DESC, id DESC"
        )
        return self.db.query_all(sql, (user_id,))

    def list_all_for_staff(self) -> list[dict[str, Any]]:
        sql = (
            "SELECT cdr.*, u.full_name AS customer_name, u.email AS customer_email "
            "FROM custom_design_requests cdr "
            "JOIN users u ON u.id = cdr.user_id "
            "ORDER BY cdr.created_at DESC, cdr.id DESC"
        )
        return self.db.query_all(sql)
