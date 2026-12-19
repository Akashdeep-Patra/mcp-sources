# Graph Report

- Generated: 2026-12-19T08:47:00Z
- Root: `/Users/akashdeep/Desktop/code/mcp-sources`
- Files: 44
- Nodes: 316
- Edges: 780
- Communities: 25

## God nodes

| Node | Kind | Degree | Location |
|------|------|--------|----------|
| `server.py` | file | 35 | src/mcp_sources/server.py:1 |
| `execute` | function | 31 | src/mcp_sources/sources/sqlite.py:67 |
| `load_test.py` | file | 29 | scripts/load_test.py:1 |
| `benchmark.py` | file | 26 | scripts/benchmark.py:1 |
| `aclose` | function | 24 | src/mcp_sources/sources/github.py:37 |
| `aclose` | function | 24 | src/mcp_sources/sources/notion.py:36 |
| `notion.py` | file | 23 | src/mcp_sources/sources/notion.py:1 |
| `SourceUnavailable` | class | 23 | src/mcp_sources/errors.py:19 |
| `github.py` | file | 20 | src/mcp_sources/sources/github.py:1 |
| `_wrap` | function | 18 | src/mcp_sources/server.py:31 |

## Communities

### tests (195 nodes)

performance_report.json, benchmark.py, load_test.py, config.py, errors.py, retry.py, server.py, github.py, notion.py, sqlite.py, conftest.py, test_live.py, test_github.py, test_isolation.py, test_load.py, test_notion.py, test_performance.py, test_server.py, test_sqlite.py, __future__, ... (+175 more)

### (root) (15 nodes)

Known limits, Architecture, Comparison with production MCP servers, Resume summary, mcp-sources, Tools, Auth per source, GitHub, Notion, SQLite, Setup, Problem, Run, Testing, README.md

### (root) 2 (14 nodes)

Guardrails that make this portable, Tested behavior, Start a new repository, Using icm-agent-memory with different agent harnesses, Auto-detect the harness, Claude Code, Cursor, Codex, Gemini CLI, Any other harness, Quick reference, Self-contained binary, Commands every harness can use, HARNESSES.md

### (root) 3 (11 nodes)

Built-in graph engine, Cleanup, License, Compatible agents, icm-guide, Commands, Guardrails, Usage, What it does, Lesson memory, SKILL.md

### docs (10 nodes)

Reports, CI, How to add a test, Unit tests, Testing Guide, Integration tests, Performance tests, Test levels, Load tests, TESTING.md

### tests/integration (9 nodes)

test_stdio_e2e.py, _server_params, _text, test_stdio_github_get_file, test_stdio_github_list_repos, test_stdio_isolation_when_notion_is_down, test_stdio_notion_search_and_get, test_stdio_sources_status, test_stdio_sqlite_e2e

### graphify-out/memory (8 nodes)

Test files, Testing, Test strategy, LESSONS.md, CONTEXT.md, - [2026-12-19 13:36:20] [04-testing] Live-tested GitHub tools with gh OAuth token; all pass. Notion untested (no token). Per-source isolation confirmed: noti..., - [2026-12-19 13:37:47] [04-testing] Live-tested all three sources: GitHub, Notion (search/get/create), SQLite. All pass. Per-source isolation confirmed. Tes..., - [2026-12-19 14:17:00] [04-testing] Added first-class test levels: integration (live + stdio e2e via MCP Client), performance (pytest thresholds + scripts/b...

### (root) 4 (7 nodes)

icm-agent-memory canonical agent rules, Guardrails, ICM stages, Design limits and current behavior, Commands, Files, ICM_RULES.md

### icm/03-implementation (7 nodes)

Workflow, Implementation, Code structure, Starting points, CONTEXT.md, - [2026-12-19 13:29:58] [03-implementation] Implemented GitHub, Notion, and SQLite sources with per-source failure isolation; 11 tools; 13 tests pass; server..., - [2026-12-19 13:58:56] [03-implementation] Production upgrade: MCP ToolError isError semantics, tool annotations, retry/backoff for safe reads, Notion datab...

### icm/01-problem (6 nodes)

Starting Point, Problem, Goal, Constraints, CONTEXT.md, - [2026-12-19 13:07:36] [01-problem] [pinned] Goal and next steps are in README.md and icm/01-problem/CONTEXT.md.

### icm/02-planning (5 nodes)

Trade-offs, Planning, Approach, Steps, CONTEXT.md

### icm/05-reflection (5 nodes)

Lessons learned, Reflection, What worked, Improvements, CONTEXT.md

### .cursor/rules (4 nodes)

Commands, Guardrails, icm-agent-memory, icm-agent-memory.mdc

### (root) 5 (4 nodes)

Skill, icm-agent-memory, Rules, CLAUDE.md

### (root) 6 (2 nodes)

icm-agent-memory - agent instructions, AGENTS.md

### (root) 7 (2 nodes)

icm-agent-memory, GEMINI.md

### reports (2 nodes)

Load Test Report, load_report.md

### reports 2 (2 nodes)

Performance Report, performance_report.md

### (root) 8 (2 nodes)

pyproject.toml, =

### .github/workflows (1 nodes)

ci.yml

### (root) 9 (1 nodes)

Makefile

### icm (1 nodes)

auto.json

### reports 3 (1 nodes)

load_report.json

### src/mcp_sources (1 nodes)

__init__.py

### src/mcp_sources/sources (1 nodes)

__init__.py

## Edges by relation

- `calls`: 406
- `contains`: 238
- `imports`: 129
- `references`: 7

## Rationale and doc notes

No `NOTE:` or `WHY:` comments found.

## Interactive view

Open `graphify-out/graph.html` in a browser to explore the graph. Use `icm graph query`, `path`, `explain`, or `affected` from the terminal.
