# Testing

## Test strategy

Four levels, each answering a different question:
- Unit: mocked HTTP, temp SQLite, in-process MCP client. `make test-short`.
- Integration: live GitHub, Notion, SQLite; real stdio MCP server. `make test-integration` (needs tokens, RUN_INTEGRATION=1, loads .env via conftest).
- Performance: latency percentiles with thresholds. `make test-performance`.
- Load: concurrent calls, zero errors, percentiles. `make test-load`.

Full details and latest results: `docs/TESTING.md`.

## Test files

- `tests/test_*.py` - unit, performance, load.
- `tests/integration/test_live.py` - live client calls.
- `tests/integration/test_stdio_e2e.py` - live server over stdio via official MCP Client.
- `scripts/benchmark.py` - writes `reports/performance_report.{json,md}`.
- `scripts/load_test.py` - writes `reports/load_report.{json,md}`.
- `make test-all` runs unit, performance, and load.
- Built-in graph checks: `icm graph update .`, `icm graph query`, and `icm graph export html`.
- Testing workflow: `.github/workflows/ci.yml` runs the test matrix (Ubuntu, macOS, Windows), performance and load, live integration, and package build on every push and pull request to `main`. A dry run of the publish workflow also runs the tests.