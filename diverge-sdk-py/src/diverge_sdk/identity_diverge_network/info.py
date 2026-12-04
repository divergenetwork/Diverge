"""What an issuer says of an account's user."""

from __future__ import annotations

from typing import Any

import httpx

from ._http import ask, json_of, success, text
from .error import AccountError
from .issuer import Issuer

__all__ = ["info"]


async def info(http: httpx.AsyncClient, issuer: Issuer, access_token: str) -> Any:
    """What `issuer` says of the user `access_token` is, now: the JSON
    object the issuer's own endpoint answers -- see
    `Issuer.info_endpoint` -- as the issuer wrote it. The rules:

    1. **The issuer's own shape.** GitHub answers a user -- its `login`,
       `name`, `avatar_url` and the rest; Google answers OpenID
       Connect's claims -- `sub`, `email`, `name`, `picture`. Nothing is
       renamed, and nothing is promised of either beyond what its issuer
       does.
    2. **Asked every time.** Nothing of the answer is kept.
    3. **Refused.** An issuer that refuses the token, `401` or `403`, is
       `refused`, `unauthorized`: the account is signed out there.
    4. **No token** is in the answer: the issuers' endpoints answer
       none.

    The token is the caller's to have, good now: from this module's own
    files, by `Accounts.info`, or from a store of its own. `http` is a
    client that follows no redirect.
    """
    response = await ask(http, "GET", issuer.info_endpoint, headers={"authorization": f"Bearer {access_token}", "accept": "application/json"})
    status = response.status_code
    # Rule 3.
    if status in (401, 403):
        raise AccountError("refused", code="unauthorized")
    body = response.content
    if not success(status):
        raise AccountError("answer", url=issuer.info_endpoint, status=status, body=text(body))
    # Rule 1.
    try:
        return json_of(body)
    except ValueError:
        raise AccountError("answer", url=issuer.info_endpoint, status=status, body=text(body)) from None
