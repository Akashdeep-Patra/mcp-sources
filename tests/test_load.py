import asyncio
import time

import httpx
import pytest
import respx

from mcp_sources.sources.github import GitHubClient, github_list_repos
from mcp_sources.sources.sqlite import SQLiteClient


@pytest.mark.asyncio
@pytest.mark.load
async def test_sqlite_concurrent_queries(tmp_path):
    client = SQLiteClient(str(tmp_path / "load.db"))
    await client.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, value TEXT)", allow_ddl=True)
    await client.execute("INSERT INTO items (value) VALUES (?)", ["x"])

    async def one():
        rows = await client.query("SELECT * FROM items WHERE id = ?", [1])
        return len(rows)

    start = time.perf_counter()
    results = await asyncio.gather(*[one() for _ in range(50)])
    elapsed = time.perf_counter() - start
    assert all(r == 1 for r in results)
    print(f"\n[load] 50 concurrent SQLite queries in {elapsed:.3f}s")


@respx.mock
@pytest.mark.asyncio
@pytest.mark.load
async def test_github_concurrent_mocked():
    respx.get("https://api.github.com/user/repos").mock(
        return_value=httpx.Response(
            200,
            json=[
                {
                    "full_name": "a/b",
                    "private": False,
                    "default_branch": "main",
                    "updated_at": "2026-01-01",
                }
            ],
        )
    )
    client = GitHubClient("token", "https://api.github.com", 5.0, retries=0, backoff=0.0)
    try:
        start = time.perf_counter()
        results = await asyncio.gather(*[github_list_repos(client) for _ in range(50)])
        elapsed = time.perf_counter() - start
        assert all(r[0]["full_name"] == "a/b" for r in results)
        print(f"\n[load] 50 concurrent mocked GitHub calls in {elapsed:.3f}s")
    finally:
        await client.aclose()