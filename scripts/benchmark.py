#!/usr/bin/env python3
"""Performance benchmark for SQLite, MCP tool calls, and mocked GitHub tools.

Run:
    .venv/bin/python scripts/benchmark.py --iterations 200 --output reports/performance_report
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import statistics
import tempfile
import time
from pathlib import Path

import httpx
import respx
from mcp import Client

from mcp_sources.config import Settings
from mcp_sources.server import _wrap, build_server
from mcp_sources.sources.github import GitHubClient, github_list_repos
from mcp_sources.sources.sqlite import SQLiteClient


def _pct(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, int(round((pct / 100) * (len(ordered) - 1))))
    return ordered[index]


def _stat(name: str, latencies: list[float]) -> dict:
    return {
        "benchmark": name,
        "n": len(latencies),
        "mean_ms": round(statistics.mean(latencies) * 1000, 3) if latencies else 0.0,
        "p50_ms": round(_pct(latencies, 50) * 1000, 3),
        "p95_ms": round(_pct(latencies, 95) * 1000, 3),
        "p99_ms": round(_pct(latencies, 99) * 1000, 3),
        "max_ms": round(max(latencies) * 1000, 3) if latencies else 0.0,
    }


async def bench_sqlite(iterations: int, tmp: str) -> dict:
    client = SQLiteClient(str(Path(tmp) / "bench.db"))
    await client.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, value TEXT)", allow_ddl=True)
    await client.execute("INSERT INTO items (value) VALUES (?)", ["seed"])
    latencies: list[float] = []
    for _ in range(iterations):
        start = time.perf_counter()
        await client.query("SELECT * FROM items WHERE id = ?", [1])
        latencies.append(time.perf_counter() - start)
    return _stat("sqlite query", latencies)


async def bench_mcp(iterations: int, tmp: str) -> dict:
    settings = Settings(sqlite_path=str(Path(tmp) / "mcp.db"), max_retries=0, retry_backoff=0.0)
    server = build_server(settings)
    async with Client(server) as client:
        latencies: list[float] = []
        for _ in range(iterations):
            start = time.perf_counter()
            await client.call_tool("sqlite_list_tables", {})
            latencies.append(time.perf_counter() - start)
    return _stat("mcp tool call (in-process)", latencies)


async def bench_wrapper(iterations: int) -> dict:
    async def noop():
        return None

    wrapped = _wrap("sqlite", noop)
    latencies: list[float] = []
    for _ in range(iterations):
        start = time.perf_counter()
        await wrapped()
        latencies.append(time.perf_counter() - start)
    return _stat("wrapper call", latencies)


async def bench_github(iterations: int) -> dict:
    with respx.mock:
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
        latencies: list[float] = []
        try:
            for _ in range(iterations):
                start = time.perf_counter()
                await github_list_repos(client)
                latencies.append(time.perf_counter() - start)
        finally:
            await client.aclose()
    return _stat("github tool (mocked)", latencies)


async def run_all(iterations: int) -> list[dict]:
    with tempfile.TemporaryDirectory() as tmp:
        return [
            await bench_sqlite(iterations, tmp),
            await bench_mcp(iterations, tmp),
            await bench_wrapper(iterations),
            await bench_github(iterations),
        ]


def _write_markdown(path: Path, results: list[dict], iterations: int) -> None:
    lines = [
        "# Performance Report",
        "",
        f"- Iterations per benchmark: {iterations}",
        "",
        "| Benchmark | N | Mean ms | P50 ms | P95 ms | P99 ms | Max ms |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in results:
        lines.append(
            f"| {r['benchmark']} | {r['n']} | {r['mean_ms']} | {r['p50_ms']} | "
            f"{r['p95_ms']} | {r['p99_ms']} | {r['max_ms']} |"
        )
    lines.append("")
    path.write_text("\n".join(lines))


def main() -> None:
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    parser = argparse.ArgumentParser(description="Benchmark mcp-sources performance.")
    parser.add_argument("--iterations", type=int, default=200)
    parser.add_argument("--output", default="")
    args = parser.parse_args()
    results = asyncio.run(run_all(args.iterations))
    print(json.dumps(results, indent=2))
    if args.output:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.with_suffix(".json").write_text(json.dumps(results, indent=2))
        _write_markdown(out.with_suffix(".md"), results, args.iterations)
        print(f"\nWrote {out.with_suffix('.json')} and {out.with_suffix('.md')}")


if __name__ == "__main__":
    main()