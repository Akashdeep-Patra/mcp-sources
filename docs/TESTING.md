# Testing Guide

This project has four test levels. Each level answers a different question. Run the level that matches the change you made.

## Test levels

| Level | Question it answers | Command | Needs tokens | Marker |
| --- | --- | --- | --- | --- |
| Unit | Does each function behave correctly with mocks and temp data? | `make test-short` | No | none |
| Integration | Do the real APIs and the real stdio server work end to end? | `make test-integration` | Yes | `integration` |
| Performance | Are latency percentiles under the thresholds? | `make test-performance` | No | `performance` |
| Load | Does the server stay correct under concurrency? | `make test-load` | No | `load` |

Run all fast levels together with `make test-all` (unit + performance + load).

## Unit tests

Files:
- `tests/test_sqlite.py` - CRUD, DDL gate, blocked keywords, multi-statement block, health.
- `tests/test_github.py` - list repos, list issues, file decode and truncation, binary payload, retry on 503, auth and rate-limit errors.
- `tests/test_notion.py` - search, block extraction, database-parent page creation, auth errors.
- `tests/test_isolation.py` - `_wrap` converts `SourceError` to `ToolError`; other sources stay healthy.
- `tests/test_server.py` - lists tools, checks annotations, checks `isError=true` through the real in-process MCP `Client`, SQLite end to end, health.
- `tests/conftest.py` - loads `.env` for integration runs and provides a temp `Settings` fixture.

Unit tests never call the network. HTTP is mocked with `respx`. SQLite uses temp files.

## Integration tests

Files:
- `tests/integration/test_live.py` - client-level calls against real GitHub, Notion, and SQLite. Includes a live isolation test.
- `tests/integration/test_stdio_e2e.py` - spawns the real server over stdio with the official MCP `Client` and calls tools:
  - `sources_status`
  - `github_list_repos`, `github_get_file` (finds a readable file from the user's repos)
  - Notion `search` and `get_page`
  - SQLite create, insert, query, list via MCP tools
  - isolation: server started without `NOTION_TOKEN` returns `isError=true` for Notion while GitHub and SQLite still answer.

Run:

```bash
make test-integration
```

Requirements:
- `GITHUB_TOKEN` and `NOTION_TOKEN` in `.env` or the environment.
- `RUN_INTEGRATION=1` (set by the Make target).
- `ALLOW_SQLITE_DDL=true` for the SQLite tool tests (set by the stdio test harness).

Notes:
- The live tests skip a source if its token is missing.
- `github_get_file` tries a small list of common file names in the user's first repos and skips if none is readable.
- The integration job in CI uses `MCP_GITHUB_TOKEN` and `MCP_NOTION_TOKEN` repository secrets; without them the source tests skip.

## Performance tests

File: `tests/test_performance.py` (marker `performance`).

| Test | What it measures | Threshold |
| --- | --- | --- |
| `test_sqlite_query_latency` | 200 sequential SQLite SELECTs | p95 < 100 ms |
| `test_wrapper_overhead` | `_wrap` runtime cost over 1000 no-op calls | p95 overhead < 5 ms |
| `test_mcp_tool_call_latency` | 100 in-process MCP tool calls | p95 < 100 ms |
| `test_mocked_github_tool_latency` | 100 mocked GitHub tool calls | p95 < 100 ms |

Thresholds are generous so CI machines pass. Each test prints p50, p95, and p99.

Standalone benchmark:

```bash
make benchmark
# writes reports/performance_report.json and reports/performance_report.md
```

Latest run (200 iterations):

| Benchmark | N | Mean ms | P50 ms | P95 ms | P99 ms | Max ms |
| --- | --- | --- | --- | --- | --- | --- |
| sqlite query | 200 | 0.799 | 0.75 | 1.084 | 1.165 | 1.182 |
| mcp tool call (in-process) | 200 | 0.86 | 0.819 | 1.089 | 1.321 | 2.337 |
| wrapper call | 200 | 0.0 | 0.0 | 0.0 | 0.0 | 0.001 |
| github tool (mocked) | 200 | 0.234 | 0.146 | 0.19 | 0.387 | 16.628 |

## Load tests

File: `tests/test_load.py` (marker `load`):
- 50 concurrent SQLite queries.
- 50 concurrent mocked GitHub calls.

Standalone load test (`scripts/load_test.py`):
- Runs concurrent requests with a semaphore.
- Sources: `sqlite` (temp file), `github` (mocked HTTP), `notion` (mocked HTTP), `mixed`, or `all`.
- Reports total, errors, error rate, elapsed, requests per second, mean, min, max, p50, p95, p99.
- Writes JSON and Markdown reports.

```bash
make load-test
# or
.venv/bin/python scripts/load_test.py --source all --concurrency 20 --total 300 --output reports/load_report
```

GitHub and Notion load runs use mocked HTTP so they do not hit rate limits. SQLite runs against a real temp database file.

Latest run (concurrency 20, 300 requests per source):

| Source | Errors | RPS | Mean ms | P50 ms | P95 ms | P99 ms | Max ms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| sqlite | 0 | 3627.95 | 5.11 | 4.8 | 8.06 | 9.54 | 10.07 |
| github (mocked) | 0 | 7229.69 | 0.13 | 0.13 | 0.18 | 0.19 | 0.46 |
| notion (mocked) | 0 | 7876.32 | 0.12 | 0.12 | 0.17 | 0.18 | 0.44 |
| mixed | 0 | 4284.52 | 3.97 | 0.17 | 13.43 | 17.82 | 20.34 |

## Reports

`reports/` holds generated evidence:
- `performance_report.json` / `performance_report.md`
- `load_report.json` / `load_report.md`

Regenerate them with `make benchmark` and `make load-test`.

## CI

`.github/workflows/ci.yml` runs two jobs:
- `test`: install, lint, unit tests, performance tests, load tests, coverage.
- `integration`: live integration tests with repository secrets.

## How to add a test

1. Pick the lowest level that can prove the behavior.
2. Add the marker: `@pytest.mark.performance`, `@pytest.mark.load`, or `@pytest.mark.integration`.
3. Keep external calls mocked unless the test is `integration`.
4. Save a short lesson with `icm remember "text" 04-testing`.
