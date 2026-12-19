"""Notion source: client and least-privilege tools."""

from __future__ import annotations

from typing import Any, Literal

import httpx

from mcp_sources.errors import SourceAuthError, SourceUnavailable
from mcp_sources.retry import request_with_retry

NOTION_VERSION = "2022-06-28"


class NotionClient:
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
            "Notion-Version": NOTION_VERSION,
            "Content-Type": "application/json",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        self._client = httpx.AsyncClient(base_url=base_url, headers=headers, timeout=timeout)
        self._has_token = bool(token)
        self._retries = retries
        self._backoff = backoff

    async def aclose(self) -> None:
        await self._client.aclose()

    def _require_token(self) -> None:
        if not self._has_token:
            raise SourceAuthError("notion", "NOTION_TOKEN is not set")

    def _raise_for_status(self, response: httpx.Response, action: str) -> None:
        if response.status_code in (401, 403):
            raise SourceAuthError("notion", f"{action} failed: HTTP {response.status_code}")
        if response.status_code == 404:
            raise SourceUnavailable("notion", f"{action}: not found")
        if response.status_code == 429:
            raise SourceUnavailable("notion", f"{action}: rate limited")
        if response.status_code >= 400:
            raise SourceUnavailable("notion", f"{action}: HTTP {response.status_code}")

    async def _request(self, method: str, url: str, *, retry: bool = True, **kwargs) -> httpx.Response:
        try:
            if retry:
                return await request_with_retry(
                    self._client,
                    method,
                    url,
                    retries=self._retries,
                    backoff=self._backoff,
                    **kwargs,
                )
            return await self._client.request(method, url, **kwargs)
        except httpx.HTTPError as exc:
            raise SourceUnavailable("notion", f"{method.lower()} {url}: {exc}") from exc

    async def search(self, query: str, page_size: int = 10) -> dict[str, Any]:
        self._require_token()
        r = await self._request("POST", "/search", json={"query": query, "page_size": page_size})
        self._raise_for_status(r, "search")
        return r.json()

    async def get_page(self, page_id: str) -> dict[str, Any]:
        self._require_token()
        r = await self._request("GET", f"/pages/{page_id}")
        self._raise_for_status(r, "get_page")
        return r.json()

    async def get_blocks(self, block_id: str, page_size: int = 50) -> dict[str, Any]:
        self._require_token()
        r = await self._request(
            "GET", f"/blocks/{block_id}/children", params={"page_size": page_size}
        )
        self._raise_for_status(r, "get_blocks")
        return r.json()

    async def _database_title_property(self, database_id: str) -> str:
        try:
            r = await self._request("GET", f"/databases/{database_id}")
        except SourceUnavailable:
            return "title"
        if r.status_code >= 400:
            return "title"
        properties = (r.json() or {}).get("properties") or {}
        for name, schema in properties.items():
            if isinstance(schema, dict) and schema.get("type") == "title":
                return name
        return "title"

    async def create_page(
        self,
        parent_id: str,
        title: str,
        content: str | None = None,
        parent_type: Literal["page", "database"] = "page",
    ) -> dict[str, Any]:
        self._require_token()
        if parent_type not in ("page", "database"):
            raise SourceUnavailable("notion", f"invalid parent_type: {parent_type}")
        children = []
        if content:
            children.append(
                {
                    "object": "block",
                    "type": "paragraph",
                    "paragraph": {"rich_text": [{"type": "text", "text": {"content": content}}]},
                }
            )
        if parent_type == "database":
            parent = {"database_id": parent_id}
            prop_name = await self._database_title_property(parent_id)
        else:
            parent = {"page_id": parent_id}
            prop_name = "title"
        body = {
            "parent": parent,
            "properties": {prop_name: {"title": [{"text": {"content": title}}]}},
            "children": children,
        }
        # Writes are not retried to avoid duplicate pages.
        r = await self._request("POST", "/pages", retry=False, json=body)
        self._raise_for_status(r, "create_page")
        return r.json()

    async def health(self) -> bool:
        if not self._has_token:
            return False
        try:
            r = await self._request("POST", "/search", retry=False, json={"page_size": 1})
            return r.status_code < 400
        except SourceUnavailable:
            return False


async def notion_search(
    client: NotionClient, query: str, page_size: int = 10
) -> list[dict[str, Any]]:
    data = await client.search(query, page_size)
    results = []
    for item in data.get("results", []):
        results.append(
            {
                "id": item.get("id"),
                "object": item.get("object"),
                "title": _extract_title(item),
                "url": item.get("url"),
                "last_edited_time": item.get("last_edited_time"),
            }
        )
    return results


def _extract_title(item: dict[str, Any]) -> str | None:
    props = item.get("properties", {}) or {}
    for value in props.values():
        if isinstance(value, dict) and value.get("type") == "title":
            title_list = value.get("title") or []
            return "".join(t.get("plain_text", "") for t in title_list) or None
    return item.get("title")


def _rich_text(payload: dict[str, Any]) -> str:
    return "".join(rt.get("plain_text", "") for rt in (payload.get("rich_text") or []))


def _block_text(block: dict[str, Any]) -> str | None:
    kind = block.get("type")
    payload = block.get(kind, {}) if isinstance(kind, str) else {}
    if kind == "paragraph":
        return _rich_text(payload)
    if isinstance(kind, str) and kind.startswith("heading_"):
        level = kind.split("_")[-1]
        return "#" * int(level) + " " + _rich_text(payload)
    if kind == "bulleted_list_item":
        return "- " + _rich_text(payload)
    if kind == "numbered_list_item":
        return "1. " + _rich_text(payload)
    if kind == "to_do":
        mark = "[x]" if payload.get("checked") else "[ ]"
        return f"{mark} " + _rich_text(payload)
    if kind == "quote":
        return "> " + _rich_text(payload)
    if kind == "code":
        return "```\n" + _rich_text(payload) + "\n```"
    return None


async def notion_get_page(client: NotionClient, page_id: str) -> dict[str, Any]:
    page = await client.get_page(page_id)
    blocks = await client.get_blocks(page_id)
    texts = []
    for block in blocks.get("results", []):
        text = _block_text(block)
        if text is not None:
            texts.append(text)
    return {
        "id": page.get("id"),
        "url": page.get("url"),
        "properties": page.get("properties"),
        "content": "\n".join(texts).strip(),
    }


async def notion_create_page(
    client: NotionClient,
    parent_id: str,
    title: str,
    content: str | None = None,
    parent_type: Literal["page", "database"] = "page",
) -> dict[str, Any]:
    data = await client.create_page(parent_id, title, content, parent_type)
    return {"id": data.get("id"), "url": data.get("url"), "created": True}