"""Performance tests with latency percentiles and safe thresholds."""

import time

import httpx
import pytest
import respx
from mcp import Client

from mcp_sources.config import Settings
from mcp_sources.server import _wrap, build_server
from mcp_sources.sources.github import GitHubClient, github_list_repos
from mcp_sources.sources.sqlite import SQLiteClient

pytestmark = pytest.mark.performance


def _pct(values: list[float], pct: float) -> float:
    ordered = sorted(values)
    index = min(len(ordered) - 1, int(round((pct / 100) * (len(ordered) - 1))))
    return ordered[index]


def _report(name: str, latencies: list[float]) -> None:
    print(
        f"\n[perf] {name}: n={len(latencies)} "
        f"p50={_pct(latencies, 50) * 1000:.3f}ms "
        f"p95={_pct(latencies, 95) * 1000:.3f}ms "
        f"p99={_pct(latencies, 99) * 1000:.3f}ms"
    )


@pytest.mark.asyncio
async def test_sqlite_query_latency(tmp_path):
    client = SQLiteClient(str(tmp_path / "perf.db"))
    await client.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, value TEXT)", allow_ddl=True)
    await client.execute("INSERT INTO items (value) VALUES (?)", ["seed"])

    latencies: list[float] = []
    for _ in range(200):
        start = time.perf_counter()
        rows = await client.query("SELECT * FROM items WHERE id = ?", [1])
        latencies.append(time.perf_counter() - start)
        assert len(rows) == 1

    _report("sqlite query", latencies)
    assert _pct(latencies, 95) < 0.1


@pytest.mark.asyncio
async def test_wrapper_overhead(tmp_path):
    async def noop():
        return None

    wrapped = _wrap("sqlite", noop)
    iterations = 1000
    direct: list[float] = []
    through: list[float] = []
    for _ in range(iterations):
        start = time.perf_counter()
        await noop()
        direct.append(time.perf_counter() - start)
        start = time.perf_counter()
        await wrapped()
        through.append(time.perf_counter() - start)

    overhead_p95 = _pct(through, 95) - _pct(direct, 50)
    _report("wrapper call", through)
    print(f"[perf] wrapper overhead p95={overhead_p95 * 1000:.3f}ms")
    assert overhead_p95 < 0.005


@pytest.mark.asyncio
async def test_mcp_tool_call_latency(tmp_path):
    settings = Settings(
        sqlite_path=str(tmp_path / "mcp_perf.db"),
        max_retries=0,
        retry_backoff=0.0,
    )
    server = build_server(settings)
    async with Client(server) as client:
        latencies: list[float] = []
        for _ in range(100):
            start = time.perf_counter()
            result = await client.call_tool("sqlite_list_tables", {})
            latencies.append(time.perf_counter() - start)
            assert result.is_error is False
    _report("mcp tool call (in-process)", latencies)
    assert _pct(latencies, 95) < 0.1


@respx.mock
@pytest.mark.asyncio
async def test_mocked_github_tool_latency():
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
        latencies: list[float] = []
        for _ in range(100):
            start = time.perf_counter()
            out = await github_list_repos(client)
            latencies.append(time.perf_counter() - start)
            assert out[0]["full_name"] == "a/b"
    finally:
        await client.aclose()
    _report("github tool (mocked)", latencies)
    assert _pct(latencies, 95) < 0.1