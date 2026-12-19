import json

import httpx
import pytest
import respx

from mcp_sources.errors import SourceAuthError
from mcp_sources.sources.notion import (
    NotionClient,
    notion_create_page,
    notion_get_page,
    notion_search,
)


@respx.mock
async def test_search():
    payload = {
        "results": [
            {
                "id": "p1",
                "object": "page",
                "url": "u",
                "last_edited_time": "t",
                "properties": {"title": {"type": "title", "title": [{"plain_text": "Hello"}]}},
            }
        ]
    }
    respx.post("https://api.notion.com/v1/search").mock(return_value=httpx.Response(200, json=payload))
    client = NotionClient("token", "https://api.notion.com/v1", 5.0)
    try:
        out = await notion_search(client, "hello")
        assert out[0]["title"] == "Hello"
    finally:
        await client.aclose()


@respx.mock
async def test_no_token_raises():
    client = NotionClient(None, "https://api.notion.com/v1", 5.0)
    try:
        with pytest.raises(SourceAuthError):
            await notion_search(client, "hello")
    finally:
        await client.aclose()


@respx.mock
async def test_get_page_extracts_block_types():
    respx.get("https://api.notion.com/v1/pages/p1").mock(
        return_value=httpx.Response(200, json={"id": "p1", "url": "u", "properties": {}})
    )
    blocks = {
        "results": [
            {"type": "heading_1", "heading_1": {"rich_text": [{"plain_text": "Title"}]}},
            {"type": "paragraph", "paragraph": {"rich_text": [{"plain_text": "Body"}]}},
            {"type": "bulleted_list_item", "bulleted_list_item": {"rich_text": [{"plain_text": "Item"}]}},
            {"type": "to_do", "to_do": {"checked": True, "rich_text": [{"plain_text": "Done"}]}},
        ]
    }
    respx.get("https://api.notion.com/v1/blocks/p1/children").mock(
        return_value=httpx.Response(200, json=blocks)
    )
    client = NotionClient("token", "https://api.notion.com/v1", 5.0)
    try:
        out = await notion_get_page(client, "p1")
        assert "# Title" in out["content"]
        assert "- Item" in out["content"]
        assert "[x] Done" in out["content"]
    finally:
        await client.aclose()


@respx.mock
async def test_create_page_in_database_uses_database_parent():
    respx.get("https://api.notion.com/v1/databases/db1").mock(
        return_value=httpx.Response(
            200, json={"properties": {"Name": {"type": "title"}, "Status": {"type": "select"}}}
        )
    )
    captured = {}

    def handler(request):
        captured["body"] = json.loads(request.content)
        return httpx.Response(200, json={"id": "new", "url": "u"})

    respx.post("https://api.notion.com/v1/pages").mock(side_effect=handler)
    client = NotionClient("token", "https://api.notion.com/v1", 5.0)
    try:
        out = await notion_create_page(client, "db1", "Row", parent_type="database")
        assert out["created"] is True
        body = captured["body"]
        assert body["parent"] == {"database_id": "db1"}
        assert "Name" in body["properties"]
    finally:
        await client.aclose()