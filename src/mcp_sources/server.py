"""Entry point for the mcp-sources MCP server."""

from __future__ import annotations

import contextlib
import logging
import sys
from importlib.metadata import PackageNotFoundError, version
from typing import Any, Literal

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from mcp_sources.config import Settings, load_settings
from mcp_sources.errors import SourceError
from mcp_sources.sources import github as gh_src
from mcp_sources.sources import notion as notion_src
from mcp_sources.sources import sqlite as sqlite_src
from mcp_sources.sources.github import GitHubClient
from mcp_sources.sources.notion import NotionClient
from mcp_sources.sources.sqlite import SQLiteClient

READ_ONLY_REMOTE = ToolAnnotations(read_only_hint=True, open_world_hint=True)
READ_ONLY_LOCAL = ToolAnnotations(read_only_hint=True, open_world_hint=False)
WRITE_REMOTE = ToolAnnotations(read_only_hint=False, destructive_hint=False, open_world_hint=True)
WRITE_LOCAL = ToolAnnotations(read_only_hint=False, destructive_hint=False, open_world_hint=False)
DDL_LOCAL = ToolAnnotations(read_only_hint=False, destructive_hint=True, open_world_hint=False)


def _wrap(source: str, coro_factory):
    """Run a source call and convert failures into MCP tool errors.

    A ToolError becomes an MCP result with isError=true. The model can read
    the message and retry. Other sources are not affected.
    """

    async def runner(*args: Any, **kwargs: Any) -> Any:
        try:
            return await coro_factory(*args, **kwargs)
        except ToolError:
            raise
        except SourceError as exc:
            raise ToolError(str(exc)) from exc
        except Exception as exc:  # noqa: BLE001
            raise ToolError(f"{source}: {type(exc).__name__}: {exc}") from exc

    return runner


def _package_version() -> str:
    try:
        return version("mcp-sources")
    except PackageNotFoundError:
        return "0.0.0"


def build_server(settings: Settings | None = None) -> MCPServer:
    settings = settings or load_settings()

    github = GitHubClient(
        settings.github_token,
        settings.github_base_url,
        settings.request_timeout,
        retries=settings.max_retries,
        backoff=settings.retry_backoff,
    )
    notion = NotionClient(
        settings.notion_token,
        settings.notion_base_url,
        settings.request_timeout,
        retries=settings.max_retries,
        backoff=settings.retry_backoff,
    )
    sqlite = SQLiteClient(settings.sqlite_path)

    @contextlib.asynccontextmanager
    async def lifespan(server: MCPServer):
        try:
            yield {}
        finally:
            await github.aclose()
            await notion.aclose()

    server = MCPServer(
        name="mcp-sources",
        title="mcp-sources",
        description="MCP server exposing GitHub, Notion, and a local SQLite database.",
        version=_package_version(),
        instructions=(
            "Tools are grouped by source (github_, notion_, sqlite_). "
            "Each source fails independently; a failure in one does not affect the others. "
            "Tool errors carry isError=true with a short message you can act on."
        ),
        lifespan=lifespan,
    )

    # GitHub tools
    @server.tool(
        description="List repositories for the authenticated GitHub user.",
        annotations=READ_ONLY_REMOTE,
    )
    async def github_list_repos(per_page: int = 20) -> Any:
        return await _wrap("github", lambda: gh_src.github_list_repos(github, per_page))()

    @server.tool(
        description="Get a file's contents from a GitHub repository. Use max_chars to cap large files.",
        annotations=READ_ONLY_REMOTE,
    )
    async def github_get_file(
        owner: str, repo: str, path: str, ref: str | None = None, max_chars: int = 10000
    ) -> Any:
        return await _wrap(
            "github", lambda: gh_src.github_get_file(github, owner, repo, path, ref, max_chars)
        )()

    @server.tool(
        description="List issues in a GitHub repository.",
        annotations=READ_ONLY_REMOTE,
    )
    async def github_list_issues(
        owner: str, repo: str, state: str = "open", per_page: int = 20
    ) -> Any:
        return await _wrap(
            "github", lambda: gh_src.github_list_issues(github, owner, repo, state, per_page)
        )()

    @server.tool(
        description="Create an issue in a GitHub repository.",
        annotations=WRITE_REMOTE,
    )
    async def github_create_issue(
        owner: str, repo: str, title: str, body: str | None = None
    ) -> Any:
        return await _wrap(
            "github", lambda: gh_src.github_create_issue(github, owner, repo, title, body)
        )()

    # Notion tools
    @server.tool(
        description="Search Notion pages and databases by query.",
        annotations=READ_ONLY_REMOTE,
    )
    async def notion_search(query: str, page_size: int = 10) -> Any:
        return await _wrap("notion", lambda: notion_src.notion_search(notion, query, page_size))()

    @server.tool(
        description="Get a Notion page and its text content.",
        annotations=READ_ONLY_REMOTE,
    )
    async def notion_get_page(page_id: str) -> Any:
        return await _wrap("notion", lambda: notion_src.notion_get_page(notion, page_id))()

    @server.tool(
        description="Create a Notion page under a parent page or database.",
        annotations=WRITE_REMOTE,
    )
    async def notion_create_page(
        parent_id: str,
        title: str,
        content: str | None = None,
        parent_type: Literal["page", "database"] = "page",
    ) -> Any:
        return await _wrap(
            "notion",
            lambda: notion_src.notion_create_page(
                notion, parent_id, title, content, parent_type
            ),
        )()

    # SQLite tools
    @server.tool(
        description="List tables in the local SQLite database.",
        annotations=READ_ONLY_LOCAL,
    )
    async def sqlite_list_tables() -> Any:
        return await _wrap("sqlite", lambda: sqlite_src.sqlite_list_tables(sqlite))()

    @server.tool(
        description="Run a read-only SELECT query against SQLite.",
        annotations=READ_ONLY_LOCAL,
    )
    async def sqlite_query(sql: str, params: list[Any] | None = None) -> Any:
        return await _wrap("sqlite", lambda: sqlite_src.sqlite_query(sqlite, sql, params))()

    @server.tool(
        description="Run an INSERT/UPDATE/DELETE/REPLACE statement against SQLite.",
        annotations=WRITE_LOCAL,
    )
    async def sqlite_execute(sql: str, params: list[Any] | None = None) -> Any:
        return await _wrap("sqlite", lambda: sqlite_src.sqlite_execute(sqlite, sql, params))()

    if settings.allow_sqlite_ddl:

        @server.tool(
            description="Run a CREATE/DROP/ALTER statement against SQLite. Enabled by ALLOW_SQLITE_DDL.",
            annotations=DDL_LOCAL,
        )
        async def sqlite_execute_ddl(sql: str, params: list[Any] | None = None) -> Any:
            return await _wrap(
                "sqlite", lambda: sqlite_src.sqlite_execute_ddl(sqlite, sql, params)
            )()

    # Health
    @server.tool(
        description="Report whether each source is reachable.",
        annotations=READ_ONLY_REMOTE,
    )
    async def sources_status() -> Any:
        return {
            "github": await github.health(),
            "notion": await notion.health(),
            "sqlite": await sqlite.health(),
        }

    return server


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        stream=sys.stderr,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    server = build_server()
    server.run("stdio")


if __name__ == "__main__":
    main()