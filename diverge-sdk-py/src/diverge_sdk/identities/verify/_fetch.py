"""Fetching an issuer's key set."""

from __future__ import annotations

import json
import time
from typing import Any

import httpx

from .._discovery import at, discover
from ._entry import Entry, Jwk
from .error import VerifyError

__all__: list[str] = []

_SHORTEST = 60
"""The shortest a `max-age` holds a key set for, in seconds."""

_LONGEST = 24 * 60 * 60
"""The longest a `max-age` holds a key set for, in seconds."""


async def fetch(http: httpx.AsyncClient, issuer: str, lifetime: float) -> Entry:
    """`issuer`'s key set, fetched now -- rule 6 -- and when it stops
    being fresh, rule 4; `lifetime` seconds where no `max-age` is
    named."""
    try:
        jwks_uri = (await discover(http, issuer)).jwks_uri
    except Exception as error:  # noqa: BLE001 - every failure is a fetch's
        raise VerifyError("fetch", why=str(error)) from error
    if jwks_uri is None:
        raise VerifyError("fetch", why=f"the document at `{at(issuer)}` names no jwks_uri")
    try:
        response = await http.get(jwks_uri, follow_redirects=False)
        if response.status_code >= 400:
            response.raise_for_status()
        age = _max_age(response.headers.get("cache-control"))
        seconds = lifetime if age is None else min(max(age, _SHORTEST), _LONGEST)
        body: Any = json.loads(response.content)
    except (httpx.HTTPError, ValueError) as error:
        raise VerifyError("fetch", why=str(error)) from error
    keys: Any = body.get("keys") if isinstance(body, dict) else None  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
    if not isinstance(keys, list) or not all(isinstance(key, dict) for key in keys):  # pyright: ignore[reportUnknownVariableType]
        raise VerifyError("fetch", why=f"the key set at `{jwks_uri}` is no JSON Web Key Set")
    held: tuple[Jwk, ...] = tuple(keys)  # pyright: ignore[reportUnknownVariableType, reportUnknownArgumentType]
    fetched = time.monotonic()
    return Entry(held, fetched, fetched + seconds)


def _max_age(cache_control: str | None) -> int | None:
    """The `max-age` a `Cache-Control` value names, in seconds, where it
    names one."""
    if cache_control is None:
        return None
    for directive in cache_control.split(","):
        trimmed = directive.strip()
        if trimmed.startswith("max-age="):
            value = trimmed[len("max-age=") :].strip('"')
            if value.isascii() and value.isdigit():
                return int(value)
    return None
