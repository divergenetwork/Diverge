"""Who a login signed in, and what an ID token says."""

from __future__ import annotations

import json
from typing import Any

import httpx

from diverge_sdk.identities import _base64url  # pyright: ignore[reportPrivateUsage]

from ._answered import Answered
from ._http import ask, json_of, success
from .account import usable
from .error import AccountError
from .issuer import Asked, Who

__all__: list[str] = []


def claims(jwt: str) -> dict[str, Any] | None:
    """The claims of `jwt`, its payload read and nothing checked; `None`
    when it is no JWT. A token taken from an issuer's token endpoint
    itself, over TLS, is read so -- OpenID Connect Core §3.1.3.7."""
    parts = jwt.split(".")
    if len(parts) < 2:
        return None
    data = _base64url.decode(parts[1], False)
    if data is None:
        return None
    try:
        value: Any = json.loads(data.decode("utf-8"))
    except ValueError:
        return None
    return value if isinstance(value, dict) else None  # pyright: ignore[reportUnknownVariableType]


async def who(http: httpx.AsyncClient, how: Who, tokens: Answered) -> str:
    """The id of the user `tokens` are for, as `how` learns it -- see
    the rules, rule 3. The rules:

    1. `Asked`: the URL is asked with the access token as its bearer,
       and the answer's `id` -- a number, written as its digits, or text
       -- is the user's. An issuer that answered no access token, an
       answer that is not a success, and one with no `id` are `id`.
    2. `id_token`: the ID token's claims are read, and its `sub` is the
       user's. No ID token, and one with no `sub`, are `id`.
    3. An id that cannot name a file is `id`.
    """
    if isinstance(how, Asked):
        # Rule 1.
        token = tokens.access_token
        if token is None:
            raise AccountError("id")
        response = await ask(http, "GET", how.url, headers={"authorization": f"Bearer {token}", "accept": "application/json"})
        if not success(response.status_code):
            raise AccountError("id")
        try:
            answer: Any = json_of(response.content)
        except ValueError as error:
            raise AccountError("http", cause=error) from error
        named: Any = answer.get("id") if isinstance(answer, dict) else None  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
        if isinstance(named, bool) or not isinstance(named, (int, float, str)):
            raise AccountError("id")
        id = named if isinstance(named, str) else str(named)
    else:
        # Rule 2.
        read = claims(tokens.id_token) if tokens.id_token is not None else None
        sub = read.get("sub") if read is not None else None
        if not isinstance(sub, str):
            raise AccountError("id")
        id = sub
    # Rule 3.
    if not usable(id):
        raise AccountError("id")
    return id
