import pytest
from mcp import Client

from mcp_sources.config import Settings
from mcp_sources.server import build_server


@pytest.mark.asyncio
async def test_lists_tools_and_annotations(settings):
    server = build_server(settings)
    async with Client(server) as client:
        result = await client.list_tools()
        names = {t.name for t in result.tools}
        assert "github_list_repos" in names
        assert "sqlite_execute" in names
        assert "sqlite_execute_ddl" not in names
        tool = next(t for t in result.tools if t.name == "github_list_repos")
        assert tool.annotations is not None
        assert tool.annotations.read_only_hint is True


@pytest.mark.asyncio
async def test_ddl_tool_registered_when_enabled(tmp_path):
    settings = Settings(
        sqlite_path=str(tmp_path / "ddl.db"),
        allow_sqlite_ddl=True,
        max_retries=0,
        retry_backoff=0.0,
    )
    server = build_server(settings)
    async with Client(server) as client:
        result = await client.list_tools()
        names = {t.name for t in result.tools}
        assert "sqlite_execute_ddl" in names


@pytest.mark.asyncio
async def test_tool_error_is_returned_as_is_error(settings):
    server = build_server(settings)
    async with Client(server) as client:
        result = await client.call_tool("notion_search", {"query": "x"})
        assert result.is_error is True
        text = "".join(getattr(c, "text", "") for c in result.content)
        assert "NOTION_TOKEN" in text


@pytest.mark.asyncio
async def test_sqlite_end_to_end_via_mcp(tmp_path):
    settings = Settings(
        sqlite_path=str(tmp_path / "e2e.db"),
        allow_sqlite_ddl=True,
        max_retries=0,
        retry_backoff=0.0,
    )
    server = build_server(settings)
    async with Client(server) as client:
        await client.call_tool("sqlite_execute_ddl", {"sql": "CREATE TABLE items (id INTEGER, name TEXT)"})
        await client.call_tool(
            "sqlite_execute", {"sql": "INSERT INTO items VALUES (?, ?)", "params": [1, "one"]}
        )
        result = await client.call_tool("sqlite_query", {"sql": "SELECT * FROM items"})
        assert result.is_error is False
        text = "".join(getattr(c, "text", "") for c in result.content)
        assert "one" in text


@pytest.mark.asyncio
async def test_health_reports_sqlite(settings):
    server = build_server(settings)
    async with Client(server) as client:
        result = await client.call_tool("sources_status", {})
        assert result.is_error is False
        text = "".join(getattr(c, "text", "") for c in result.content)
        assert '"sqlite":true' in text.replace(" ", "")