import os
import tempfile

import pytest

from mcp_sources.errors import SourceUnavailable
from mcp_sources.sources.sqlite import (
    SQLiteClient,
    sqlite_execute,
    sqlite_execute_ddl,
    sqlite_list_tables,
    sqlite_query,
)


@pytest.fixture
async def db_path():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    os.remove(path)
    yield path
    for suffix in ("", "-wal", "-shm"):
        try:
            os.remove(path + suffix)
        except FileNotFoundError:
            pass


@pytest.mark.asyncio
async def test_create_and_query(db_path):
    client = SQLiteClient(db_path)
    await sqlite_execute_ddl(client, "CREATE TABLE t (id INTEGER PRIMARY KEY, name TEXT)")
    await client.execute("INSERT INTO t (name) VALUES (?)", ["alice"])
    tables = await sqlite_list_tables(client)
    assert "t" in tables
    rows = await sqlite_query(client, "SELECT * FROM t")
    assert rows == [{"id": 1, "name": "alice"}]


@pytest.mark.asyncio
async def test_query_rejects_non_select(db_path):
    client = SQLiteClient(db_path)
    with pytest.raises(SourceUnavailable):
        await sqlite_query(client, "DROP TABLE t")


@pytest.mark.asyncio
async def test_execute_rejects_ddl_by_default(db_path):
    client = SQLiteClient(db_path)
    with pytest.raises(SourceUnavailable):
        await sqlite_execute(client, "CREATE TABLE t (id INTEGER)")


@pytest.mark.asyncio
async def test_execute_ddl_tool_allows_ddl(db_path):
    client = SQLiteClient(db_path)
    await sqlite_execute_ddl(client, "CREATE TABLE t (id INTEGER)")
    tables = await sqlite_list_tables(client)
    assert "t" in tables


@pytest.mark.asyncio
async def test_execute_rejects_blocked_keyword(db_path):
    client = SQLiteClient(db_path)
    await sqlite_execute_ddl(client, "CREATE TABLE t (id INTEGER)")
    with pytest.raises(SourceUnavailable):
        await sqlite_execute(client, "PRAGMA table_info(t)")


@pytest.mark.asyncio
async def test_execute_rowcount(db_path):
    client = SQLiteClient(db_path)
    await sqlite_execute_ddl(client, "CREATE TABLE t (id INTEGER, n INTEGER)")
    res = await client.execute("INSERT INTO t VALUES (1, 2)")
    assert res["rowcount"] == 1
    res2 = await client.execute("UPDATE t SET n = 3 WHERE id = 1")
    assert res2["rowcount"] == 1


@pytest.mark.asyncio
async def test_multi_statement_blocked(db_path):
    client = SQLiteClient(db_path)
    with pytest.raises(SourceUnavailable):
        await sqlite_query(client, "SELECT 1; SELECT 2")


@pytest.mark.asyncio
async def test_health(db_path):
    client = SQLiteClient(db_path)
    assert await client.health() is True