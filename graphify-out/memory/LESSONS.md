# Lessons Learned

Auto-created by icm init. Agent saves lessons here automatically.
- [2026-12-19 13:07:36] [01-problem] [pinned] Goal and next steps are in README.md and icm/01-problem/CONTEXT.md.
- [2026-12-19 13:29:58] [03-implementation] Implemented GitHub, Notion, and SQLite sources with per-source failure isolation; 11 tools; 13 tests pass; server runs over stdio.
- [2026-12-19 13:36:20] [04-testing] Live-tested GitHub tools with gh OAuth token; all pass. Notion untested (no token). Per-source isolation confirmed: notion returns error payload while github/sqlite keep working.
- [2026-12-19 13:37:47] [04-testing] Live-tested all three sources: GitHub, Notion (search/get/create), SQLite. All pass. Per-source isolation confirmed. Test page archived.
- [2026-12-19 13:58:56] [03-implementation] Production upgrade: MCP ToolError isError semantics, tool annotations, retry/backoff for safe reads, Notion database parents + richer block extraction, SQLite WAL/busy timeout + DDL gating, ruff+coverage+CI, unit/integration/load tests all green.
- [2026-12-19 14:17:00] [04-testing] Added first-class test levels: integration (live + stdio e2e via MCP Client), performance (pytest thresholds + scripts/benchmark.py), load (concurrency + scripts/load_test.py). Reports in reports/. Docs in docs/TESTING.md. All green.
- [2026-12-21 00:36:52] [05-reflection] Agent instruction files (AGENTS.md, CLAUDE.md, GEMINI.md, ICM_RULES.md, HARNESSES.md, SKILL.md, Cursor rule) now use mcp-sources names and project commands. Added RELEASING.md and SECURITY.md.
