"""Errors raised by individual sources.

Each source raises these instead of leaking raw HTTP or DB errors, so
the MCP server can report a clean per-source failure without crashing
other sources.
"""

from __future__ import annotations


class SourceError(Exception):
    """Base class for any source failure."""

    def __init__(self, source: str, message: str) -> None:
        self.source = source
        super().__init__(f"{source}: {message}")


class SourceUnavailable(SourceError):
    """Source is down, rate-limited, or misconfigured."""


class SourceAuthError(SourceUnavailable):
    """Missing or invalid credentials for a source."""