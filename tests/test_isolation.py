import pytest
from mcp.server.mcpserver.exceptions import ToolError

from mcp_sources.errors import SourceUnavailable
from mcp_sources.server import _wrap


@pytest.mark.asyncio
async def test_wrap_converts_source_error_to_tool_error():
    async def boom():
        raise SourceUnavailable("github", "down")

    with pytest.raises(ToolError) as exc:
        await _wrap("github", boom)()
    assert "github: down" in str(exc.value)


@pytest.mark.asyncio
async def test_wrap_passes_success():
    async def ok():
        return {"value": 42}

    res = await _wrap("sqlite", ok)()
    assert res == {"value": 42}


@pytest.mark.asyncio
async def test_other_sources_unaffected():
    async def gh_fail():
        raise SourceUnavailable("github", "rate limited")

    async def sql_ok():
        return [{"id": 1}]

    with pytest.raises(ToolError):
        await _wrap("github", gh_fail)()
    sql_res = await _wrap("sqlite", sql_ok)()
    assert sql_res == [{"id": 1}]