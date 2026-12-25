"""Plain-SQL MySQL Database helper (PyMySQL, no ORM)."""

from __future__ import annotations

import logging
import re
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import pymysql
from pymysql.cursors import DictCursor

logger = logging.getLogger(__name__)

_VALID_DB_NAME = re.compile(r"^[A-Za-z0-9_]{1,64}$")


def _split_sql_statements(sql_text: str) -> list[str]:
    """Split a SQL script into statements while respecting quoted string literals."""
    lines: list[str] = []
    for line in sql_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("--") or not stripped:
            continue
        lines.append(line)
    cleaned = "\n".join(lines)

    statements: list[str] = []
    buf: list[str] = []
    in_single = False
    escape = False
    for ch in cleaned:
        if escape:
            buf.append(ch)
            escape = False
            continue
        if ch == "\\" and in_single:
            buf.append(ch)
            escape = True
            continue
        if ch == "'":
            in_single = not in_single
            buf.append(ch)
            continue
        if ch == ";" and not in_single:
            stmt = "".join(buf).strip()
            if stmt:
                statements.append(stmt)
            buf = []
            continue
        buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        statements.append(tail)
    return statements


class Database:
    """Manages MySQL connections, parameterised queries, and schema initialisation."""

    def __init__(
        self,
        host: str,
        port: int,
        user: str,
        password: str,
        database: str,
        charset: str = "utf8mb4",
        schema_path: Path | None = None,
    ) -> None:
        if not _VALID_DB_NAME.match(database):
            raise ValueError(f"Invalid MySQL database name: {database!r}")
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.database = database
        self.charset = charset
        self.schema_path = schema_path or (
            Path(__file__).resolve().parents[2] / "database" / "schema.sql"
        )

    def _connect(self, include_db: bool = True) -> pymysql.connections.Connection:
        """Open a PyMySQL connection using DictCursor."""
        kwargs: dict[str, Any] = {
            "host": self.host,
            "port": self.port,
            "user": self.user,
            "password": self.password,
            "charset": self.charset,
            "cursorclass": DictCursor,
            "autocommit": False,
        }
        if include_db:
            kwargs["database"] = self.database
        return pymysql.connect(**kwargs)

    @contextmanager
    def connection(self) -> Iterator[pymysql.connections.Connection]:
        """Yield a connection that commits on success and rolls back on exception."""
        conn = self._connect(include_db=True)
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def ensure_database_exists(self) -> None:
        """Create the configured MySQL database if it does not already exist."""
        conn = self._connect(include_db=False)
        try:
            with conn.cursor() as cur:
                cur.execute(
                    f"CREATE DATABASE IF NOT EXISTS `{self.database}` "
                    "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
            conn.commit()
        finally:
            conn.close()

    def ensure_schema(self) -> None:
        """Create missing tables automatically on startup from database/schema.sql."""
        self.ensure_database_exists()
        if not self.schema_path.exists():
            raise FileNotFoundError(f"Schema SQL file not found: {self.schema_path}")

        statements = _split_sql_statements(self.schema_path.read_text(encoding="utf-8"))
        with self.connection() as conn:
            with conn.cursor() as cur:
                for stmt in statements:
                    upper = stmt.upper()
                    # Skip CREATE DATABASE / USE so the configured DB_NAME is always targeted.
                    if upper.startswith("CREATE DATABASE") or upper.startswith("USE "):
                        continue
                    cur.execute(stmt)
                self._ensure_missing_columns(cur)
        logger.info("Verified MySQL schema for database '%s'.", self.database)

    def _ensure_missing_columns(self, cur: Any) -> None:
        """Safely add new columns if upgrading an existing jewelnest database."""
        cur.execute(
            "SELECT COUNT(*) AS cnt FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'products' AND COLUMN_NAME = 'low_stock_threshold'",
            (self.database,),
        )
        row = cur.fetchone()
        if row and int(row["cnt"]) == 0:
            cur.execute(
                "ALTER TABLE `products` "
                "ADD COLUMN `low_stock_threshold` INT NOT NULL DEFAULT 3 AFTER `stock_quantity`"
            )

    def run_sql_file(self, sql_file: Path) -> None:
        """Execute a SQL file (such as seed.sql) against the configured database."""
        statements = _split_sql_statements(sql_file.read_text(encoding="utf-8"))
        with self.connection() as conn:
            with conn.cursor() as cur:
                for stmt in statements:
                    upper = stmt.upper()
                    if upper.startswith("CREATE DATABASE") or upper.startswith("USE "):
                        continue
                    cur.execute(stmt)

    def query_all(self, sql: str, params: tuple | list | dict | None = None) -> list[dict[str, Any]]:
        """Execute a parameterised SELECT returning all rows as dictionaries."""
        with self.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params or ())
                return list(cur.fetchall())

    def query_one(
        self, sql: str, params: tuple | list | dict | None = None
    ) -> dict[str, Any] | None:
        """Execute a parameterised SELECT returning a single row or None."""
        with self.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params or ())
                return cur.fetchone()

    def execute(
        self,
        sql: str,
        params: tuple | list | dict | None = None,
        return_lastrowid: bool = False,
    ) -> int:
        """Execute a parameterised INSERT/UPDATE/DELETE statement."""
        with self.connection() as conn:
            with conn.cursor() as cur:
                affected = cur.execute(sql, params or ())
                if return_lastrowid:
                    return int(cur.lastrowid)
                return int(affected)

    def execute_many(self, sql: str, params_list: list[tuple | list | dict]) -> int:
        """Execute a parameterised statement in batch."""
        if not params_list:
            return 0
        with self.connection() as conn:
            with conn.cursor() as cur:
                return int(cur.executemany(sql, params_list))

    def health_check(self) -> bool:
        """Return True if the database answers a simple SELECT 1."""
        row = self.query_one("SELECT 1 AS ok")
        return bool(row and row.get("ok") == 1)
