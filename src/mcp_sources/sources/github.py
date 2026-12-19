"""GitHub source: client and least-privilege tools."""

from __future__ import annotations

import base64
from typing import Any

import httpx

from mcp_sources.errors import SourceAuthError, SourceUnavailable
from mcp_sources.retry import request_with_retry

GITHUB_API_VERSION = "2022-11-28"


class GitHubClient:
    def __init__(
        self,
        token: str | None,
        base_url: str,
        timeout: float,
        *,
        retries: int = 2,
        backoff: float = 0.5,
    ) -> None:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": GITHUB_API_VERSION,
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        self._client = httpx.AsyncClient(base_url=base_url, headers=headers, timeout=timeout)
        self._has_token = bool(token)
        self._retries = retries
        self._backoff = backoff

    async def aclose(self) -> None:
        await self._client.aclose()

    def _raise_for_status(self, response: httpx.Response, action: str) -> None:
        if response.status_code in (401, 403):
            raise SourceAuthError("github", f"{action} failed: HTTP {response.status_code}")
        if response.status_code == 404:
            raise SourceUnavailable("github", f"{action}: not found")
        if response.status_code == 429:
            raise SourceUnavailable("github", f"{action}: rate limited")
        if response.status_code >= 400:
            raise SourceUnavailable("github", f"{action}: HTTP {response.status_code}")

    async def _get(self, url: str, *, params: dict[str, Any] | None = None) -> httpx.Response:
        try:
            return await request_with_retry(
                self._client,
                "GET",
                url,
                retries=self._retries,
                backoff=self._backoff,
                params=params,
            )
        except httpx.HTTPError as exc:
            raise SourceUnavailable("github", f"request failed: {exc}") from exc

    async def list_repos(self, per_page: int = 20) -> list[dict[str, Any]]:
        if not self._has_token:
            raise SourceAuthError("github", "GITHUB_TOKEN is not set")
        r = await self._get("/user/repos", params={"per_page": per_page, "sort": "updated"})
        self._raise_for_status(r, "list_repos")
        return r.json()

    async def get_file(
        self, owner: str, repo: str, path: str, ref: str | None = None
    ) -> dict[str, Any]:
        params = {}
        if ref:
            params["ref"] = ref
        r = await self._get(f"/repos/{owner}/{repo}/contents/{path}", params=params)
        self._raise_for_status(r, "get_file")
        data = r.json()
        if isinstance(data, dict) and data.get("encoding") == "base64" and data.get("content"):
            try:
                data["decoded_content"] = base64.b64decode(data["content"]).decode("utf-8", "replace")
            except Exception:  # noqa: BLE001
                data["decoded_content"] = None
        return data

    async def list_issues(
        self, owner: str, repo: str, state: str = "open", per_page: int = 20
    ) -> list[dict[str, Any]]:
        r = await self._get(
            f"/repos/{owner}/{repo}/issues",
            params={"state": state, "per_page": per_page},
        )
        self._raise_for_status(r, "list_issues")
        return r.json()

    async def create_issue(
        self, owner: str, repo: str, title: str, body: str | None = None
    ) -> dict[str, Any]:
        if not self._has_token:
            raise SourceAuthError("github", "GITHUB_TOKEN is not set")
        # Writes are never retried to avoid duplicate issues.
        try:
            r = await self._client.post(
                f"/repos/{owner}/{repo}/issues",
                json={"title": title, "body": body},
            )
        except httpx.HTTPError as exc:
            raise SourceUnavailable("github", f"create_issue: {exc}") from exc
        self._raise_for_status(r, "create_issue")
        return r.json()

    async def health(self) -> bool:
        try:
            r = await self._get("/rate_limit")
            return r.status_code < 400
        except httpx.HTTPError:
            return False


# Tool functions (plain, testable). They accept a client and return trimmed data.


async def github_list_repos(client: GitHubClient, per_page: int = 20) -> list[dict[str, Any]]:
    data = await client.list_repos(per_page)
    return [
        {
            "full_name": r.get("full_name"),
            "private": r.get("private"),
            "default_branch": r.get("default_branch"),
            "updated_at": r.get("updated_at"),
        }
        for r in data
    ]


async def github_get_file(
    client: GitHubClient,
    owner: str,
    repo: str,
    path: str,
    ref: str | None = None,
    max_chars: int = 10000,
) -> dict[str, Any]:
    data = await client.get_file(owner, repo, path, ref)
    out = {
        key: data.get(key)
        for key in ("name", "path", "sha", "size", "type", "html_url")
    }
    decoded = data.get("decoded_content")
    if decoded is not None:
        if len(decoded) > max_chars:
            out["decoded_content"] = decoded[:max_chars]
            out["truncated"] = True
        else:
            out["decoded_content"] = decoded
            out["truncated"] = False
    else:
        # Binary or undecodable file: expose the base64 payload without slicing it.
        out["content_base64"] = data.get("content")
    return out


async def github_list_issues(
    client: GitHubClient, owner: str, repo: str, state: str = "open", per_page: int = 20
) -> list[dict[str, Any]]:
    data = await client.list_issues(owner, repo, state, per_page)
    return [
        {
            "number": i.get("number"),
            "title": i.get("title"),
            "state": i.get("state"),
            "user": (i.get("user") or {}).get("login"),
            "created_at": i.get("created_at"),
            "html_url": i.get("html_url"),
        }
        for i in data
        if "pull_request" not in i
    ]


async def github_create_issue(
    client: GitHubClient, owner: str, repo: str, title: str, body: str | None = None
) -> dict[str, Any]:
    data = await client.create_issue(owner, repo, title, body)
    return {
        "number": data.get("number"),
        "title": data.get("title"),
        "html_url": data.get("html_url"),
        "state": data.get("state"),
    }