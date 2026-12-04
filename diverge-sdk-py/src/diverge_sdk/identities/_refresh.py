"""Spending the refresh token for new tokens."""

from __future__ import annotations

import httpx

from ._oauth import Tokens, post
from ._record import Record
from .error import IdentityError
from .key import Key

__all__: list[str] = []


async def refresh(http: httpx.AsyncClient, record: Record, key: Key) -> None:
    """Refresh `record` at its token endpoint, OAuth 2.0 §6, as its
    public client: its refresh token, its client id, and its `resource`
    where it has one, with a proof that the sender holds `key`, the
    identity's key on this host, which the access token answered is to
    be bound to. The answer's tokens are taken into `record`; the
    caller writes it. A refusal as `invalid_grant` is `signed_out`, any
    other `refused`."""
    form = [("grant_type", "refresh_token"), ("refresh_token", record.refresh_token), ("client_id", record.client_id)]
    if record.resource is not None:
        form.append(("resource", record.resource))
    answer = await post(http, record.token_endpoint, form, key, Tokens)
    if answer.answered is not None:
        record.take(answer.answered)
        return
    refusal = answer.refused
    assert refusal is not None
    if refusal.error == "invalid_grant":
        raise IdentityError("signed_out", name=record.name())
    raise IdentityError("refused", code=refusal.error, description=refusal.error_description)
