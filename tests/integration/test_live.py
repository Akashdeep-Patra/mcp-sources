"""Live integration tests against real GitHub, Notion, and SQLite.

Run with: make test-integration
Requires GITHUB_TOKEN and NOTION_TOKEN in the environment or .env.
"""

import os

import pytest

if not os.getenv("RUN_INTEGRATION"):
    pytest.skip("set RUN_INTEGRATION=1 to run integration tests", allow_module_level=True)

from mcp_sources.errors import SourceError  # noqa: E402
from mcp_sources.sources.github import GitHubClient, github_list_repos  # noqa: E402
from mcp_sources.sources.notion import NotionClient, notion_search  # noqa: E402
from mcp_sources.sources.sqlite import SQLiteClient  # noqa: E402

pytestmark = pytest.mark.integration


@pytest.mark.asyncio
async def test_github_live_list_repos():
    token = os.getenv("GITHUB_TOKEN")
    if not token:
        pytest.skip("GITHUB_TOKEN not set")
    client = GitHubClient(
        token, os.getenv("GITHUB_BASE_URL", "https://api.github.com"), 15.0, retries=1, backoff=0.1
    )
    try:
        repos = await github_list_repos(client, 3)
        assert isinstance(repos, list)
        assert all("full_name" in r for r in repos)
    finally:
        await client.aclose()


@pytest.mark.asyncio
async def test_notion_live_search():
    token = os.getenv("NOTION_TOKEN")
    if not token:
        pytest.skip("NOTION_TOKEN not set")
    client = NotionClient(
        token, os.getenv("NOTION_BASE_URL", "https://api.notion.com/v1"), 15.0, retries=1, backoff=0.1
    )
    try:
        results = await notion_search(client, "", 5)
        assert isinstance(results, list)
    finally:
        await client.aclose()


@pytest.mark.asyncio
async def test_sqlite_live_roundtrip(tmp_path):
    client = SQLiteClient(str(tmp_path / "live.db"))
    await client.execute("CREATE TABLE t (id INTEGER, name TEXT)", allow_ddl=True)
    await client.execute("INSERT INTO t VALUES (?, ?)", [1, "ok"])
    rows = await client.query("SELECT * FROM t")
    assert rows == [{"id": 1, "name": "ok"}]


@pytest.mark.asyncio
async def test_isolation_live_notion_missing_while_github_works(tmp_path):
    # Simulates one source down (bad Notion token) while others still answer.
    token = os.getenv("GITHUB_TOKEN")
    if not token:
        pytest.skip("GITHUB_TOKEN not set")
    gh = GitHubClient(token, "https://api.github.com", 15.0, retries=0, backoff=0.0)
    bad_notion = NotionClient(None, "https://api.notion.com/v1", 15.0, retries=0, backoff=0.0)
    sql = SQLiteClient(str(tmp_path / "iso.db"))
    try:
        repos = await github_list_repos(gh, 1)
        assert isinstance(repos, list)
        with pytest.raises(SourceError):
            await notion_search(bad_notion, "x")
        assert await sql.health() is True
    finally:
        await gh.aclose()
        await bad_notion.aclose()