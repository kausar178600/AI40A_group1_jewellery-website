"""Audit & customer activity log model."""

from __future__ import annotations

from typing import Any

from app.models.base_model import BaseModel


class ActivityLogModel(BaseModel):
    """Records security, profile, and catalogue actions."""

    table_name = "activity_log"
    allowed_columns = frozenset(
        {
            "user_id",
            "actor_role",
            "action",
            "entity_type",
            "entity_id",
            "details",
            "ip_address",
        }
    )

    def record(
        self,
        action: str,
        details: str,
        user_id: int | None = None,
        actor_role: str = "guest",
        entity_type: str = "",
        entity_id: int | None = None,
        ip_address: str = "",
    ) -> int:
        return self.create(
            {
                "user_id": user_id,
                "actor_role": actor_role[:40],
                "action": action[:100],
                "entity_type": entity_type[:60],
                "entity_id": entity_id,
                "details": details,
                "ip_address": ip_address[:64],
            }
        )

    def list_for_user(self, user_id: int, limit: int = 15) -> list[dict[str, Any]]:
        sql = (
            "SELECT * FROM activity_log WHERE user_id = %s "
            "ORDER BY created_at DESC, id DESC LIMIT %s"
        )
        return self.db.query_all(sql, (user_id, int(limit)))

    def list_recent(self, limit: int = 15) -> list[dict[str, Any]]:
        sql = (
            "SELECT * FROM activity_log "
            "ORDER BY created_at DESC, id DESC LIMIT %s"
        )
        return self.db.query_all(sql, (int(limit),))







