"""SQLite source: client and least-privilege tools."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import aiosqlite

from mcp_sources.errors import SourceUnavailable

DML_RE = re.compile(r"^\s*(INSERT|UPDATE|DELETE|REPLACE)\b", re.IGNORECASE)
DDL_RE = re.compile(r"^\s*(CREATE|DROP|ALTER)\b", re.IGNORECASE)
BLOCKED_KEYWORDS = ("attach", "detach", "pragma", "vacuum", "reindex")


class SQLiteClient:
    def __init__(self, db_path: str, *, busy_timeout_ms: int = 5000) -> None:
        self.db_path = db_path
        self.busy_timeout_ms = busy_timeout_ms

    async def _connect(self) -> aiosqlite.Connection:
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        try:
            conn = await aiosqlite.connect(self.db_path)
        except Exception as exc:  # noqa: BLE001
            raise SourceUnavailable("sqlite", f"connect: {exc}") from exc
        conn.row_factory = aiosqlite.Row
        await conn.execute("PRAGMA foreign_keys = ON")
        await conn.execute(f"PRAGMA busy_timeout = {int(self.busy_timeout_ms)}")
        try:
            await conn.execute("PRAGMA journal_mode = WAL")
        except Exception:  # noqa: BLE001
            # WAL is not available for every database (for example :memory:).
            pass
        return conn

    async def list_tables(self) -> list[str]:
        conn = await self._connect()
        try:
            cur = await conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            )
            rows = await cur.fetchall()
            return [r["name"] for r in rows]
        finally:
            await conn.close()

    async def query(self, sql: str, params: list[Any] | None = None) -> list[dict[str, Any]]:
        sql_stripped = sql.strip().rstrip(";").strip()
        if not re.match(r"^\s*SELECT\b", sql_stripped, re.IGNORECASE):
            raise SourceUnavailable("sqlite", "query only allows SELECT statements")
        if ";" in sql_stripped:
            raise SourceUnavailable("sqlite", "multiple statements are not allowed")
        conn = await self._connect()
        try:
            cur = await conn.execute(sql_stripped, params or [])
            rows = await cur.fetchall()
            cols = [d[0] for d in cur.description] if cur.description else []
            return [dict(zip(cols, tuple(r), strict=False)) for r in rows]
        except Exception as exc:  # noqa: BLE001
            raise SourceUnavailable("sqlite", f"query failed: {exc}") from exc
        finally:
            await conn.close()

    async def execute(
        self, sql: str, params: list[Any] | None = None, *, allow_ddl: bool = False
    ) -> dict[str, Any]:
        sql_stripped = sql.strip().rstrip(";").strip()
        if not sql_stripped:
            raise SourceUnavailable("sqlite", "empty statement")
        if ";" in sql_stripped:
            raise SourceUnavailable("sqlite", "multiple statements are not allowed")
        lowered = sql_stripped.lower()
        if any(re.search(rf"\b{kw}\b", lowered) for kw in BLOCKED_KEYWORDS):
            raise SourceUnavailable("sqlite", "statement contains a blocked keyword")
        if DML_RE.match(sql_stripped):
            pass
        elif DDL_RE.match(sql_stripped):
            if not allow_ddl:
                raise SourceUnavailable(
                    "sqlite", "DDL is disabled; set ALLOW_SQLITE_DDL=true to enable schema changes"
                )
        else:
            raise SourceUnavailable(
                "sqlite", "execute allows INSERT/UPDATE/DELETE/REPLACE statements only"
            )
        conn = await self._connect()
        try:
            cur = await conn.execute(sql_stripped, params or [])
            await conn.commit()
            return {"rowcount": cur.rowcount, "lastrowid": cur.lastrowid}
        except Exception as exc:  # noqa: BLE001
            raise SourceUnavailable("sqlite", f"execute failed: {exc}") from exc
        finally:
            await conn.close()

    async def health(self) -> bool:
        try:
            conn = await self._connect()
            await conn.close()
            return True
        except Exception:  # noqa: BLE001
            return False


async def sqlite_list_tables(client: SQLiteClient) -> list[str]:
    return await client.list_tables()


async def sqlite_query(
    client: SQLiteClient, sql: str, params: list[Any] | None = None
) -> list[dict[str, Any]]:
    return await client.query(sql, params)


async def sqlite_execute(
    client: SQLiteClient, sql: str, params: list[Any] | None = None
) -> dict[str, Any]:
    return await client.execute(sql, params, allow_ddl=False)


async def sqlite_execute_ddl(
    client: SQLiteClient, sql: str, params: list[Any] | None = None
) -> dict[str, Any]:
    return await client.execute(sql, params, allow_ddl=True)