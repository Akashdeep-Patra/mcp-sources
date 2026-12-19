.PHONY: install test test-short test-integration test-load test-performance test-all coverage lint compile benchmark load-test

install:
	uv pip install -e ".[dev]"

test:
	.venv/bin/python -m pytest -q

test-short:
	.venv/bin/python -m pytest -q -m "not integration and not load and not performance"

test-integration:
	RUN_INTEGRATION=1 .venv/bin/python -m pytest -q -m integration -s

test-performance:
	.venv/bin/python -m pytest -q -m performance -s

test-load:
	.venv/bin/python -m pytest -q -m load -s

test-all: test-short test-performance test-load

coverage:
	.venv/bin/python -m pytest -q --cov=mcp_sources --cov-report=term-missing -m "not integration and not load and not performance"

lint:
	.venv/bin/ruff check src tests scripts

compile:
	.venv/bin/python -m compileall -q src tests scripts

benchmark:
	.venv/bin/python scripts/benchmark.py --iterations 200 --output reports/performance_report

load-test:
	.venv/bin/python scripts/load_test.py --source all --concurrency 20 --total 300 --output reports/load_report