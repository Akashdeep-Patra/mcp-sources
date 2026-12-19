import base64

import httpx
import pytest
import respx

from mcp_sources.errors import SourceAuthError, SourceUnavailable
from mcp_sources.sources.github import (
    GitHubClient,
    github_get_file,
    github_list_issues,
    github_list_repos,
)


@respx.mock
async def test_list_repos():
    respx.get("https://api.github.com/user/repos").mock(
        return_value=httpx.Response(
            200,
            json=[
                {
                    "full_name": "a/b",
                    "private": False,
                    "default_branch": "main",
                    "updated_at": "2026-01-01",
                }
            ],
        )
    )
    client = GitHubClient("token", "https://api.github.com", 5.0)
    try:
        out = await github_list_repos(client)
        assert out[0]["full_name"] == "a/b"
    finally:
        await client.aclose()


@respx.mock
async def test_list_repos_no_token_raises():
    client = GitHubClient(None, "https://api.github.com", 5.0)
    try:
        with pytest.raises(SourceAuthError):
            await github_list_repos(client)
    finally:
        await client.aclose()


@respx.mock
async def test_get_file_decodes_and_truncates():
    content = base64.b64encode(b"hello world").decode()
    respx.get("https://api.github.com/repos/o/r/contents/f.txt").mock(
        return_value=httpx.Response(
            200, json={"name": "f.txt", "path": "f.txt", "encoding": "base64", "content": content}
        )
    )
    client = GitHubClient("token", "https://api.github.com", 5.0)
    try:
        out = await github_get_file(client, "o", "r", "f.txt", max_chars=5)
        assert out["decoded_content"] == "hello"
        assert out["truncated"] is True
        assert "content" not in out
    finally:
        await client.aclose()


@respx.mock
async def test_get_file_binary_returns_base64():
    content = base64.b64encode(bytes([0, 1, 2, 255])).decode()
    respx.get("https://api.github.com/repos/o/r/contents/b.bin").mock(
        return_value=httpx.Response(200, json={"encoding": "base64", "content": content})
    )
    client = GitHubClient("token", "https://api.github.com", 5.0)
    try:
        # Force decoded_content to None to simulate an undecodable payload.
        original = client.get_file

        async def fake_get_file(owner, repo, path, ref=None):
            data = await original(owner, repo, path, ref)
            data["decoded_content"] = None
            return data

        client.get_file = fake_get_file  # type: ignore[method-assign]
        out = await github_get_file(client, "o", "r", "b.bin")
        assert out["content_base64"] == content
    finally:
        await client.aclose()


@respx.mock
async def test_retries_transient_503():
    route = respx.get("https://api.github.com/user/repos").mock(
        side_effect=[
            httpx.Response(503),
            httpx.Response(
                200,
                json=[
                    {
                        "full_name": "a/b",
                        "private": False,
                        "default_branch": "main",
                        "updated_at": "2026-01-01",
                    }
                ],
            ),
        ]
    )
    client = GitHubClient("token", "https://api.github.com", 5.0, retries=2, backoff=0.0)
    try:
        out = await github_list_repos(client)
        assert out[0]["full_name"] == "a/b"
        assert route.call_count == 2
    finally:
        await client.aclose()


@respx.mock
async def test_rate_limit_raises():
    respx.get("https://api.github.com/repos/o/r/issues").mock(
        return_value=httpx.Response(429, json={"message": "rate limited"})
    )
    client = GitHubClient("token", "https://api.github.com", 5.0, retries=0, backoff=0.0)
    try:
        with pytest.raises(SourceUnavailable):
            await github_list_issues(client, "o", "r")
    finally:
        await client.aclose()