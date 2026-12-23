"""Abstract BaseModel providing shared parameterised CRUD operations."""

from __future__ import annotations

import re
from abc import ABC
from typing import Any

from app.services.database import Database

_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _safe_ident(name: str) -> str:
    """Validate SQL identifier names (table/column) to prevent injection."""
    if not _IDENT_RE.match(name):
        raise ValueError(f"Invalid SQL identifier: {name!r}")
    return f"`{name}`"


class BaseModel(ABC):
    """Abstract base model with inheritance and parameterised MySQL queries."""

    table_name: str = ""
    primary_key: str = "id"
    allowed_columns: frozenset[str] = frozenset()

    def __init__(self, db: Database) -> None:
        if not self.table_name:
            raise ValueError(f"{self.__class__.__name__} must define table_name")
        _safe_ident(self.table_name)
        _safe_ident(self.primary_key)
        self.db = db

    def _validate_column(self, column: str) -> str:
        if self.allowed_columns and column not in self.allowed_columns and column != self.primary_key:
            raise ValueError(f"Column {column!r} is not allowed on {self.table_name}")
        return _safe_ident(column)

    def _filter_payload(self, data: dict[str, Any]) -> dict[str, Any]:
        if not self.allowed_columns:
            return {k: v for k, v in data.items() if _IDENT_RE.match(k)}
        return {k: v for k, v in data.items() if k in self.allowed_columns}

    def find_by_id(self, record_id: int) -> dict[str, Any] | None:
        """Fetch a single row by its primary key."""
        table = _safe_ident(self.table_name)
        pk = _safe_ident(self.primary_key)
        sql = f"SELECT * FROM {table} WHERE {pk} = %s LIMIT 1"
        return self.db.query_one(sql, (record_id,))

    def find_all(
        self,
        order_by: str | None = None,
        descending: bool = False,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        """Fetch all rows with optional validated ordering and pagination."""
        table = _safe_ident(self.table_name)
        sql = f"SELECT * FROM {table}"
        params: list[Any] = []
        if order_by:
            col = self._validate_column(order_by)
            direction = "DESC" if descending else "ASC"
            sql += f" ORDER BY {col} {direction}"
        if limit is not None:
            sql += " LIMIT %s OFFSET %s"
            params.extend([int(limit), max(0, int(offset))])
        return self.db.query_all(sql, params)

    def find_by_field(
        self, field: str, value: Any, many: bool = False
    ) -> dict[str, Any] | list[dict[str, Any]] | None:
        """Fetch one or many rows matching a single validated column."""
        table = _safe_ident(self.table_name)
        col = self._validate_column(field)
        if many:
            sql = f"SELECT * FROM {table} WHERE {col} = %s"
            return self.db.query_all(sql, (value,))
        sql = f"SELECT * FROM {table} WHERE {col} = %s LIMIT 1"
        return self.db.query_one(sql, (value,))

    def create(self, data: dict[str, Any]) -> int:
        """Insert a new row using parameterised values and return its new ID."""
        payload = self._filter_payload(data)
        if not payload:
            raise ValueError(f"No valid columns provided to create {self.table_name}")
        table = _safe_ident(self.table_name)
        cols = ", ".join(_safe_ident(col) for col in payload.keys())
        placeholders = ", ".join(["%s"] * len(payload))
        sql = f"INSERT INTO {table} ({cols}) VALUES ({placeholders})"
        return self.db.execute(sql, tuple(payload.values()), return_lastrowid=True)

    def update(self, record_id: int, data: dict[str, Any]) -> int:
        """Update allowed columns for a row identified by primary key."""
        payload = self._filter_payload(data)
        if not payload:
            return 0
        table = _safe_ident(self.table_name)
        pk = _safe_ident(self.primary_key)
        assignments = ", ".join(f"{_safe_ident(col)} = %s" for col in payload.keys())
        sql = f"UPDATE {table} SET {assignments} WHERE {pk} = %s"
        params = tuple(payload.values()) + (record_id,)
        return self.db.execute(sql, params)

    def delete(self, record_id: int) -> int:
        """Delete a row by primary key."""
        table = _safe_ident(self.table_name)
        pk = _safe_ident(self.primary_key)
        sql = f"DELETE FROM {table} WHERE {pk} = %s"
        return self.db.execute(sql, (record_id,))
