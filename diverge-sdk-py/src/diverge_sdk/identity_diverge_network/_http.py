"""How every request here is made."""

from __future__ import annotations

import json
from typing import Any

import httpx

from .error import AccountError

__all__: list[str] = []

USER_AGENT = "diverge"
"""What every request names itself as: GitHub's API refuses one that
names nothing."""


def client() -> httpx.AsyncClient:
    """The client the `Accounts` ask with, as the Rust's is built: no
    redirect followed, so no answer can send a request, and the token it
    carries, elsewhere; the user agent `diverge`; and no deadline."""
    return httpx.AsyncClient(follow_redirects=False, timeout=None, headers={"user-agent": USER_AGENT})


async def ask(http: httpx.AsyncClient, method: str, url: str, *, headers: dict[str, str], data: dict[str, str] | None = None, body: bytes | None = None) -> httpx.Response:
    """One request, its body read, no redirect followed; a failure to
    ask is `http`."""
    try:
        return await http.request(method, url, headers=headers, data=data, content=body, follow_redirects=False)
    except httpx.HTTPError as error:
        raise AccountError("http", cause=error) from error


def success(status: int) -> bool:
    """Whether `status` is a success."""
    return 200 <= status < 300


def text(body: bytes) -> str:
    """A body as text, as the Rust's `from_utf8_lossy` reads it."""
    return body.decode("utf-8", "replace")


def json_of(body: bytes) -> Any:
    """A body as JSON; `ValueError` where it is none."""
    return json.loads(body)
