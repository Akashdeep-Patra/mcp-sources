"""Configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    github_token: str | None = None
    github_base_url: str = "https://api.github.com"
    notion_token: str | None = None
    notion_base_url: str = "https://api.notion.com/v1"
    sqlite_path: str = "mcp_sources.db"
    request_timeout: float = 15.0
    allow_sqlite_ddl: bool = False
    max_retries: int = 2
    retry_backoff: float = 0.5


def load_settings() -> Settings:
    return Settings(
        github_token=os.getenv("GITHUB_TOKEN") or None,
        github_base_url=os.getenv("GITHUB_BASE_URL", "https://api.github.com"),
        notion_token=os.getenv("NOTION_TOKEN") or None,
        notion_base_url=os.getenv("NOTION_BASE_URL", "https://api.notion.com/v1"),
        sqlite_path=os.getenv("SQLITE_PATH", "mcp_sources.db"),
        request_timeout=float(os.getenv("REQUEST_TIMEOUT", "15")),
        allow_sqlite_ddl=_env_bool("ALLOW_SQLITE_DDL", False),
        max_retries=int(os.getenv("MAX_RETRIES", "2")),
        retry_backoff=float(os.getenv("RETRY_BACKOFF", "0.5")),
    )