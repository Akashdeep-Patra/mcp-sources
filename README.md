<div align="center">

<img src="docs/brand/banner.png" width="100%" alt="mcp-sources — MCP server for GitHub, Notion, and SQLite" />

**One MCP server for GitHub, Notion, and a local SQLite database.**

Each source fails on its own. Least-privilege tools. Async, tested, and documented for production.

<br/>

<a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/LICENSE-MIT-0f766e?style=for-the-badge&labelColor=042f2e" /></a>
<a href="https://github.com/Akashdeep-Patra/mcp-sources/issues"><img alt="PRs welcome" src="https://img.shields.io/badge/PRs-WELCOME-0f766e?style=for-the-badge&labelColor=042f2e" /></a>
<img alt="Tests" src="https://img.shields.io/badge/TESTS-42%20PASSING-0f766e?style=for-the-badge&labelColor=042f2e" />

<br/>

<img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white" />
<img alt="MCP SDK 2.x" src="https://img.shields.io/badge/MCP_SDK-2.x-0f766e?style=flat-square" />
<img alt="httpx" src="https://img.shields.io/badge/httpx-async-0f766e?style=flat-square" />
<img alt="SQLite WAL" src="https://img.shields.io/badge/SQLite-WAL-0f766e?style=flat-square" />
<img alt="pytest" src="https://img.shields.io/badge/pytest-42%20tests-0f766e?style=flat-square" />

</div>

<img src="docs/screenshots/terminal.png" alt="Terminal session showing tools/list, sources_status, an isError result, and per-source isolation" width="100%" />

---

## Why mcp-sources

| 🔌 Three real sources | 🛡️ Isolated failures | 🔐 Least privilege | 🧪 Proven in layers |
| :--- | :--- | :--- | :--- |
| GitHub, Notion, and a local SQLite file behind one MCP server over stdio. | One source down or rate-limited returns `isError=true` for that call only. The other two keep answering. | Read-only hints, SELECT-only queries, DML-only writes, and DDL behind a flag. | Unit, live integration, performance, and load tests. CI runs on every push. |

---

## What it does

- **GitHub**: list repos, read files, list issues, create issues.
- **Notion**: search pages and databases, read page content, create pages under a page or database.
- **SQLite**: list tables, run read-only SELECT queries, run DML, optional gated DDL.
- **Health**: `sources_status` reports reachability for each source.
- **Production behavior**:
  - `ToolError` becomes an MCP result with `isError=true` and a short, actionable message.
  - Tool annotations (`read_only_hint`, `destructive_hint`, `open_world_hint`) help hosts decide when to confirm.
  - Retry with exponential backoff for safe reads only. Writes are never retried.
  - SQLite uses WAL and a busy timeout for concurrent reads.
  - Tokens come from the environment only and never appear in errors or logs.

---

## Architecture

<img src="docs/assets/architecture.png" alt="MCP client over stdio to MCPServer with GitHub, Notion, and SQLite clients and per-source isolation" width="100%" />

---

## Performance and load

<img src="docs/assets/benchmarks.png" alt="Latency and load benchmark charts" width="100%" />

Local run: MCP SDK 2.4.0, Python 3.12. GitHub and Notion HTTP are mocked for load tests. SQLite runs against a real temp file. Full numbers and thresholds are in [docs/TESTING.md](docs/TESTING.md).

---

## Quick start

```bash
git clone https://github.com/Akashdeep-Patra/mcp-sources.git
cd mcp-sources

cp .env.example .env
# edit .env with your tokens

uv venv --python 3.12 .venv
uv pip install -e ".[dev]"
```

Run the server:

```bash
.venv/bin/python -m mcp_sources.server
# or
.venv/bin/mcp-sources
```

The server speaks MCP over stdio. Add it to your MCP host (for example Claude Desktop, Cursor, or Codex):

```json
{
  "mcpServers": {
    "mcp-sources": {
      "command": "/absolute/path/to/mcp-sources/.venv/bin/python",
      "args": ["-m", "mcp_sources.server"],
      "env": {
        "GITHUB_TOKEN": "your_token",
        "NOTION_TOKEN": "your_token",
        "SQLITE_PATH": "/absolute/path/to/mcp_sources.db"
      }
    }
  }
}
```

No `uv`? Use `python3.12 -m venv .venv && .venv/bin/pip install -e ".[dev]"`.

---

## Tools

GitHub (requires `GITHUB_TOKEN`):

| Tool | Mode | Notes |
| --- | --- | --- |
| `github_list_repos` | read-only | repos for the authenticated user |
| `github_get_file` | read-only | reads a file; `max_chars` caps decoded output |
| `github_list_issues` | read-only | excludes pull requests |
| `github_create_issue` | write | creates an issue |

Notion (requires `NOTION_TOKEN`):

| Tool | Mode | Notes |
| --- | --- | --- |
| `notion_search` | read-only | searches pages and databases |
| `notion_get_page` | read-only | extracts headings, paragraphs, lists, to-do, quotes, code |
| `notion_create_page` | write | `parent_type` is `page` or `database` |

SQLite (uses `SQLITE_PATH`):

| Tool | Mode | Notes |
| --- | --- | --- |
| `sqlite_list_tables` | read-only | lists tables |
| `sqlite_query` | read-only | SELECT only, single statement |
| `sqlite_execute` | write | INSERT/UPDATE/DELETE/REPLACE only |
| `sqlite_execute_ddl` | destructive | only registered when `ALLOW_SQLITE_DDL=true` |

Health:

| Tool | Mode | Notes |
| --- | --- | --- |
| `sources_status` | read-only | reachability of each source |

---

## Auth per source

### GitHub
Create a fine-grained personal access token at https://github.com/settings/tokens. Grant only the repositories and permissions you need. Read tools need read; `github_create_issue` needs Issues write. Set `GITHUB_TOKEN`. The token is read from the environment only and is never logged.

### Notion
Create an internal integration at https://www.notion.so/my-integrations. Share the target pages or databases with the integration. Set `NOTION_TOKEN`. The token is read from the environment only and is never logged. For `parent_type="database"`, the database must be shared with the integration.

### SQLite
No auth. Set `SQLITE_PATH` to a file path. The file and parent directory are created on first use. WAL mode and a busy timeout are enabled for concurrent reads.

---

## Testing

Four test levels. See [docs/TESTING.md](docs/TESTING.md) for the full strategy, thresholds, and results.

| Level | What it proves | Command | Needs tokens |
| --- | --- | --- | --- |
| Unit | Functions work with mocks and temp data | `make test-short` | No |
| Integration | Real GitHub, Notion, and SQLite work; real stdio server works | `make test-integration` | Yes |
| Performance | Latency percentiles stay under thresholds | `make test-performance` | No |
| Load | Server stays correct under concurrency | `make test-load` | No |

Fast levels together: `make test-all` (unit + performance + load). Coverage: `make coverage`. Lint: `make lint`.

Reports:
- `scripts/benchmark.py` writes `reports/performance_report.{json,md}`.
- `scripts/load_test.py` writes `reports/load_report.{json,md}`.

Latest metrics (local):
- Performance (200 iterations): SQLite query p95 1.084 ms; in-process MCP tool call p95 1.089 ms; mocked GitHub p95 0.19 ms.
- Load (concurrency 20, 300 per source): 0 errors for SQLite, mocked GitHub, mocked Notion, and mixed; SQLite 3628 req/s (p95 8.06 ms); mixed 4285 req/s (p95 13.43 ms).
- Integration: 10 tests pass against live GitHub, Notion, and SQLite over the real stdio server.

The testing workflow runs on every push, every pull request, and on manual dispatch. It has four jobs:
- `test`: lint and unit tests with coverage on Ubuntu, macOS, and Windows.
- `performance`: latency benchmarks with thresholds.
- `integration`: live tests against real APIs when tokens are configured.
- `build`: builds the wheel and sdist.

The publish workflow runs on a `v*` tag push or manual dispatch. You can pick `patch`, `minor`, or `major`, or set an exact version. It has a `dry_run` option. It runs tests, checks that `pyproject.toml` matches the tag, builds the wheel and sdist, writes `SHA256SUMS`, creates the tag, and publishes a GitHub Release with all files. It also tries PyPI with trusted publishing when the `pypi` environment is configured.

---

## Under the hood

<details>
<summary><b>Stack, request flow, and project layout</b> (click to open)</summary>

<br/>

**Stack:** Python 3.11+ · official MCP Python SDK 2.x · httpx · aiosqlite · pytest · respx · ruff

**Request flow**

```mermaid
sequenceDiagram
    participant C as MCP client
    participant S as MCPServer
    participant W as _wrap()
    participant G as GitHub / Notion / SQLite

    C->>S: tools/call github_list_repos
    S->>W: run tool closure
    W->>G: async client call
    alt success
        G-->>W: data
        W-->>C: JSON result (isError=false)
    else source failure
        G-->>W: SourceError
        W-->>C: ToolError (isError=true)
        Note over C,G: other sources stay available
    end
```

**Project layout**

```text
mcp-sources/
├── src/mcp_sources/
│   ├── server.py          # MCPServer, tool registration, annotations
│   ├── config.py          # env settings
│   ├── errors.py          # SourceError types
│   ├── retry.py           # retry/backoff for safe reads
│   └── sources/
│       ├── github.py      # GitHubClient + tools
│       ├── notion.py      # NotionClient + tools
│       └── sqlite.py      # SQLiteClient + tools
├── tests/                 # unit, performance, load, integration
├── scripts/               # benchmark.py, load_test.py
├── docs/                  # brand assets, diagrams, testing guide
├── reports/               # generated performance and load reports
└── .github/workflows/     # testing (ci.yml) and publish (release.yml)
```

</details>

---

## Known limits

- GitHub rate limits apply; a 429 surfaces as a tool error.
- Notion API version is pinned to `2022-06-28`.
- `sqlite_query` accepts a single SELECT. `sqlite_execute` accepts single DML statements. DDL requires `ALLOW_SQLITE_DDL=true`.
- Responses are trimmed to keep tool output small.
- Load tests mock GitHub and Notion HTTP to avoid rate limits.
- The demo video is not yet recorded.

---

## Project docs

- [Testing guide](docs/TESTING.md)
- [Release guide](RELEASING.md)
- [Security policy](SECURITY.md)
- [Agent instructions](AGENTS.md) and [ICM rules](ICM_RULES.md)
- [Performance report](reports/performance_report.md)
- [Load report](reports/load_report.md)
- [Brand assets](docs/brand)
- [Architecture diagram](docs/assets/architecture.png)
- [Terminal screenshot](docs/screenshots/terminal.png)

---

## License

MIT © Akashdeep Patra
