"""Server-level integration tests over the real stdio transport.

These spawn the actual MCP server process and call tools through the
official MCP Client. They need a live GitHub and Notion token.

Run with: make test-integration
"""

import json
import os
import sys
from pathlib import Path

import pytest

if not os.getenv("RUN_INTEGRATION"):
    pytest.skip("set RUN_INTEGRATION=1 to run integration tests", allow_module_level=True)

from mcp import Client, StdioServerParameters  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
pytestmark = pytest.mark.integration


def _server_params(tmp_path, *, with_notion: bool = True) -> StdioServerParameters:
    env = dict(os.environ)
    env["SQLITE_PATH"] = str(tmp_path / "e2e.db")
    env["ALLOW_SQLITE_DDL"] = "true"
    env["MAX_RETRIES"] = "1"
    env["RETRY_BACKOFF"] = "0.1"
    if not with_notion:
        env.pop("NOTION_TOKEN", None)
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "mcp_sources.server"],
        cwd=str(REPO_ROOT),
        env=env,
    )


def _text(result) -> str:
    return "".join(getattr(block, "text", "") for block in result.content)


@pytest.mark.asyncio
async def test_stdio_sources_status(tmp_path):
    async with Client(_server_params(tmp_path)) as client:
        result = await client.call_tool("sources_status", {})
        assert result.is_error is False
        body = _text(result).replace(" ", "")
        assert '"sqlite":true' in body


@pytest.mark.asyncio
async def test_stdio_github_list_repos(tmp_path):
    if not os.getenv("GITHUB_TOKEN"):
        pytest.skip("GITHUB_TOKEN not set")
    async with Client(_server_params(tmp_path)) as client:
        result = await client.call_tool("github_list_repos", {"per_page": 3})
        assert result.is_error is False
        assert "full_name" in _text(result)


@pytest.mark.asyncio
async def test_stdio_github_get_file(tmp_path):
    if not os.getenv("GITHUB_TOKEN"):
        pytest.skip("GITHUB_TOKEN not set")
    async with Client(_server_params(tmp_path)) as client:
        repos_result = await client.call_tool("github_list_repos", {"per_page": 5})
        assert repos_result.is_error is False
        repos = [json.loads(getattr(b, "text", "{}")) for b in repos_result.content]
        if not repos:
            pytest.skip("no repos available")
        succeeded = False
        for repo in repos:
            owner = repo["full_name"].split("/")[0]
            name = repo["full_name"].split("/")[1]
            for filename in ("README.md", "pyproject.toml", "package.json", "AGENTS.md"):
                res = await client.call_tool(
                    "github_get_file",
                    {"owner": owner, "repo": name, "path": filename, "max_chars": 200},
                )
                if not res.is_error:
                    succeeded = True
                    break
            if succeeded:
                break
        if not succeeded:
            pytest.skip("no readable file found in the first repos")


@pytest.mark.asyncio
async def test_stdio_sqlite_e2e(tmp_path):
    async with Client(_server_params(tmp_path)) as client:
        r = await client.call_tool(
            "sqlite_execute_ddl", {"sql": "CREATE TABLE t (id INTEGER, name TEXT)"}
        )
        assert r.is_error is False
        r = await client.call_tool(
            "sqlite_execute", {"sql": "INSERT INTO t VALUES (?, ?)", "params": [1, "ok"]}
        )
        assert r.is_error is False
        r = await client.call_tool("sqlite_query", {"sql": "SELECT * FROM t"})
        assert r.is_error is False
        assert "ok" in _text(r)
        r = await client.call_tool("sqlite_list_tables", {})
        assert r.is_error is False
        assert "t" in _text(r)


@pytest.mark.asyncio
async def test_stdio_notion_search_and_get(tmp_path):
    if not os.getenv("NOTION_TOKEN"):
        pytest.skip("NOTION_TOKEN not set")
    async with Client(_server_params(tmp_path)) as client:
        result = await client.call_tool("notion_search", {"query": "", "page_size": 5})
        assert result.is_error is False
        items = [json.loads(getattr(b, "text", "{}")) for b in result.content]
        if not items:
            pytest.skip("no notion pages accessible")
        page_id = items[0]["id"]
        page = await client.call_tool("notion_get_page", {"page_id": page_id})
        assert page.is_error is False
        assert page_id.replace("-", "") in _text(page).replace("-", "")


@pytest.mark.asyncio
async def test_stdio_isolation_when_notion_is_down(tmp_path):
    params = _server_params(tmp_path, with_notion=False)
    async with Client(params) as client:
        notion = await client.call_tool("notion_search", {"query": "x"})
        assert notion.is_error is True
        assert "NOTION_TOKEN" in _text(notion)

        sqlite = await client.call_tool("sqlite_list_tables", {})
        assert sqlite.is_error is False

        status = await client.call_tool("sources_status", {})
        body = _text(status).replace(" ", "")
        assert '"notion":false' in body
        assert '"sqlite":true' in body

        if os.getenv("GITHUB_TOKEN"):
            github = await client.call_tool("github_list_repos", {"per_page": 1})
            assert github.is_error is False