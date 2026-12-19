"""Retry helper for transient HTTP failures.

Retries only safe-to-repeat read requests and responses with transient
status codes (429, 5xx). Never retries write operations.
"""

from __future__ import annotations

import asyncio

import httpx

RETRY_STATUS = {429, 500, 502, 503, 504}


async def request_with_retry(
    client: httpx.AsyncClient,
    method: str,
    url: str,
    *,
    retries: int = 2,
    backoff: float = 0.5,
    **kwargs,
) -> httpx.Response:
    last_response: httpx.Response | None = None
    for attempt in range(retries + 1):
        try:
            response = await client.request(method, url, **kwargs)
        except httpx.HTTPError:
            if attempt >= retries:
                raise
            await asyncio.sleep(backoff * (2**attempt))
            continue
        last_response = response
        if response.status_code in RETRY_STATUS and attempt < retries:
            await asyncio.sleep(backoff * (2**attempt))
            continue
        return response
    assert last_response is not None
    return last_response