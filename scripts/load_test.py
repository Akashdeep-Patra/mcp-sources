#!/usr/bin/env python3
"""Load test the three sources with concurrency and latency percentiles.

GitHub and Notion runs use mocked HTTP so they do not hit real rate limits.
SQLite runs against a temporary database file.

Run:
    .venv/bin/python scripts/load_test.py --source all --concurrency 20 --total 300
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

from mcp_sources.sources.github import GitHubClient, github_list_repos
from mcp_sources.sources.notion import NotionClient, notion_search
from mcp_sources.sources.sqlite import SQLiteClient


def _pct(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, int(round((pct / 100) * (len(ordered) - 1))))
    return ordered[index]


def _summarize(source: str, total: int, concurrency: int, errors: int, latencies: list[float], elapsed: float) -> dict:
    return {
        "source": source,
        "total": total,
        "concurrency": concurrency,
        "errors": errors,
        "error_rate": round(errors / total, 4) if total else 0.0,
        "elapsed_s": round(elapsed, 4),
        "rps": round(total / elapsed, 2) if elapsed else 0.0,
        "mean_ms": round(statistics.mean(latencies) * 1000, 2) if latencies else 0.0,
        "min_ms": round(min(latencies) * 1000, 2) if latencies else 0.0,
        "max_ms": round(max(latencies) * 1000, 2) if latencies else 0.0,
        "p50_ms": round(_pct(latencies, 50) * 1000, 2),
        "p95_ms": round(_pct(latencies, 95) * 1000, 2),
        "p99_ms": round(_pct(latencies, 99) * 1000, 2),
    }


async def _drive(make_call, concurrency: int, total: int):
    sem = asyncio.Semaphore(concurrency)
    latencies: list[float] = []
    errors = 0

    async def one(index: int):
        nonlocal errors
        async with sem:
            start = time.perf_counter()
            try:
                await make_call(index)
            except Exception:  # noqa: BLE001
                errors += 1
            finally:
                latencies.append(time.perf_counter() - start)

    start = time.perf_counter()
    await asyncio.gather(*[one(i) for i in range(total)])
    elapsed = time.perf_counter() - start
    return errors, latencies, elapsed


async def run_sqlite(concurrency: int, total: int) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        client = SQLiteClient(str(Path(tmp) / "load.db"))
        await client.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, value TEXT)", allow_ddl=True)
        await client.execute("INSERT INTO items (value) VALUES (?)", ["seed"])

        async def call(_index: int):
            rows = await client.query("SELECT * FROM items WHERE id = ?", [1])
            if not rows:
                raise RuntimeError("no rows")

        errors, latencies, elapsed = await _drive(call, concurrency, total)
        return _summarize("sqlite", total, concurrency, errors, latencies, elapsed)


async def run_github(concurrency: int, total: int) -> dict:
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
        try:

            async def call(_index: int):
                out = await github_list_repos(client)
                if not out:
                    raise RuntimeError("empty")

            errors, latencies, elapsed = await _drive(call, concurrency, total)
        finally:
            await client.aclose()
    return _summarize("github (mocked)", total, concurrency, errors, latencies, elapsed)


async def run_notion(concurrency: int, total: int) -> dict:
    with respx.mock:
        respx.post("https://api.notion.com/v1/search").mock(
            return_value=httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "id": "p1",
                            "object": "page",
                            "url": "u",
                            "last_edited_time": "t",
                            "properties": {
                                "title": {"type": "title", "title": [{"plain_text": "Hello"}]}
                            },
                        }
                    ]
                },
            )
        )
        client = NotionClient("token", "https://api.notion.com/v1", 5.0, retries=0, backoff=0.0)
        try:

            async def call(_index: int):
                out = await notion_search(client, "hello")
                if not out:
                    raise RuntimeError("empty")

            errors, latencies, elapsed = await _drive(call, concurrency, total)
        finally:
            await client.aclose()
    return _summarize("notion (mocked)", total, concurrency, errors, latencies, elapsed)


async def run_mixed(concurrency: int, total: int) -> dict:
    with tempfile.TemporaryDirectory() as tmp, respx.mock:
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
        respx.post("https://api.notion.com/v1/search").mock(
            return_value=httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "id": "p1",
                            "object": "page",
                            "url": "u",
                            "last_edited_time": "t",
                            "properties": {
                                "title": {"type": "title", "title": [{"plain_text": "Hello"}]}
                            },
                        }
                    ]
                },
            )
        )
        sql = SQLiteClient(str(Path(tmp) / "mixed.db"))
        await sql.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, value TEXT)", allow_ddl=True)
        await sql.execute("INSERT INTO items (value) VALUES (?)", ["seed"])
        gh = GitHubClient("token", "https://api.github.com", 5.0, retries=0, backoff=0.0)
        nt = NotionClient("token", "https://api.notion.com/v1", 5.0, retries=0, backoff=0.0)
        try:

            async def call(index: int):
                kind = index % 3
                if kind == 0:
                    await sql.query("SELECT * FROM items WHERE id = ?", [1])
                elif kind == 1:
                    await github_list_repos(gh)
                else:
                    await notion_search(nt, "hello")

            errors, latencies, elapsed = await _drive(call, concurrency, total)
        finally:
            await gh.aclose()
            await nt.aclose()
    return _summarize("mixed", total, concurrency, errors, latencies, elapsed)


async def run(source: str, concurrency: int, total: int) -> list[dict]:
    if source == "all":
        return [
            await run_sqlite(concurrency, total),
            await run_github(concurrency, total),
            await run_notion(concurrency, total),
            await run_mixed(concurrency, total),
        ]
    runners = {
        "sqlite": run_sqlite,
        "github": run_github,
        "notion": run_notion,
        "mixed": run_mixed,
    }
    return [await runners[source](concurrency, total)]


def _write_markdown(path: Path, results: list[dict], concurrency: int, total: int) -> None:
    lines = [
        "# Load Test Report",
        "",
        f"- Requests per source: {total}",
        f"- Concurrency: {concurrency}",
        "",
        "| Source | Errors | RPS | Mean ms | P50 ms | P95 ms | P99 ms | Max ms |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in results:
        lines.append(
            f"| {r['source']} | {r['errors']} | {r['rps']} | {r['mean_ms']} | "
            f"{r['p50_ms']} | {r['p95_ms']} | {r['p99_ms']} | {r['max_ms']} |"
        )
    lines.append("")
    path.write_text("\n".join(lines))


def main() -> None:
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    parser = argparse.ArgumentParser(description="Load test the mcp-sources sources.")
    parser.add_argument(
        "--source", choices=["sqlite", "github", "notion", "mixed", "all"], default="all"
    )
    parser.add_argument("--concurrency", type=int, default=20)
    parser.add_argument("--total", type=int, default=300)
    parser.add_argument("--output", default="")
    args = parser.parse_args()

    results = asyncio.run(run(args.source, args.concurrency, args.total))
    print(json.dumps(results, indent=2))
    if args.output:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.with_suffix(".json").write_text(json.dumps(results, indent=2))
        _write_markdown(out.with_suffix(".md"), results, args.concurrency, args.total)
        print(f"\nWrote {out.with_suffix('.json')} and {out.with_suffix('.md')}")


if __name__ == "__main__":
    main()