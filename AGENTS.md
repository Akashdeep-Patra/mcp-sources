# mcp-sources - agent instructions

Follow `ICM_RULES.md`. It is the single source of truth for commands, guardrails, ICM stages, files, and documented design limits.

Quick start (ICM workflow):

```bash
icm session
icm recall
icm guide
icm remember "lesson text" 05-reflection
icm clean
```

Project commands:

```bash
make test-short                         # unit tests
make test-integration                   # live tests (needs tokens in .env)
make test-all                           # unit, performance, load
make lint                               # ruff
make coverage                           # unit tests with coverage
make benchmark load-test                # regenerate reports/
```

Read `docs/TESTING.md` for test levels. Read `RELEASING.md` for releases. Read `SECURITY.md` for vulnerability reports.
