"""Website content, banners, notices, and policy management model (Sprint 5)."""

from __future__ import annotations

import re
from datetime import date
from typing import Any

from app.models.base_model import BaseModel


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.strip().lower()).strip("-") or "content-item"


class CmsModel(BaseModel):
    """Manages banners, notices, and policies with scheduled publication dates."""

    table_name = "website_contents"
    allowed_columns = frozenset(
        {
            "slug",
            "content_type",
            "title",
            "body",
            "image_url",
            "promo_link",
            "status",
            "start_date",
            "end_date",
            "effective_date",
            "updated_by",
        }
    )

    def list_active_for_public(self, content_type: str | None = None) -> list[dict[str, Any]]:
        today = date.today().isoformat()
        sql = (
            "SELECT * FROM website_contents "
            "WHERE status = 'published' "
            "AND (start_date IS NULL OR start_date <= %s) "
            "AND (end_date IS NULL OR end_date >= %s)"
        )
        params: list[Any] = [today, today]
        if content_type:
            sql += " AND content_type = %s"
            params.append(content_type)
        sql += " ORDER BY COALESCE(effective_date, start_date, DATE(created_at)) DESC, id DESC"
        return self.db.query_all(sql, params)

    def list_all_for_admin(self) -> list[dict[str, Any]]:
        sql = (
            "SELECT wc.*, u.full_name AS updated_by_name "
            "FROM website_contents wc "
            "LEFT JOIN users u ON u.id = wc.updated_by "
            "ORDER BY FIELD(wc.status, 'published', 'draft', 'archived'), wc.updated_at DESC"
        )
        return self.db.query_all(sql)

    def unique_slug(self, title: str, exclude_id: int | None = None) -> str:
        base = _slugify(title)
        cand = base
        idx = 2
        while True:
            row = self.db.query_one("SELECT id FROM website_contents WHERE slug = %s LIMIT 1", (cand,))
            if not row or (exclude_id is not None and int(row["id"]) == exclude_id):
                return cand
            cand = f"{base}-{idx}"
            idx += 1
