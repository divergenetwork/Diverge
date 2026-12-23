"""What a server's response frame carries for an accounts agents create."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.civilization.endpoints.accounts.agents.lease import Lease
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

__all__ = [
    "Frame",
    "FRAME",
    "Created",
    "Exists",
    "ErrorVariant",
    "CREATED",
    "NOT_FOUND",
    "FORBIDDEN",
    "ERROR",
    "EXISTS",
    "encode",
    "decode",
]


class Created(Strict):
    """The agent is held, newly; the lease is when it ends. Tag `0`."""

    created: Lease


class ErrorVariant(Strict):
    """A failure; nothing changed. See `shared.error.Error` for why it says
    so little. Tag `3`."""

    error: shared_error.Error


class Exists(Strict):
    """The account held the agent already; its lease is renewed, and is
    when it now ends. Tag `4`."""

    exists: Lease


Frame = Created | Exists | Literal["not_found", "forbidden"] | ErrorVariant
"""A create's answer: made, held already and renewed, no such
account, forbidden, or a failure.

One question and one reply: exactly one of these per scope, before the
finish that ends it. A payload leads with one byte saying which (`0`
created, `1` not_found, `2` forbidden, `3` error, `4` exists) and the
rest is that variant's own JSON, where it has any.

`created`: the agent is held, newly, and the lease is when it ends.
`exists`: the account held the agent already; its lease is renewed, and
is when it now ends. `not_found`: no account is the one named; nothing
changed.

`forbidden` is an answer every endpoint has: the account the request is
served for holds no grant allowing what the request asks over what it
names, and nothing changed (see `civilization.grant`). As JSON, for a client
that prints what the civilization answered: the variant, snake case, over its
payload (`{"error":...}`), and a bare variant the string alone
(`"not_found"`); the wire is the tag byte and the payload, never this."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

CREATED = 0
"""Tag for `created`."""
NOT_FOUND = 1
"""Tag for `not_found`."""
FORBIDDEN = 2
"""Tag for `forbidden`."""
ERROR = 3
"""Tag for `error`."""
EXISTS = 4
"""Tag for `exists`."""


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own JSON, if it has any."""
    if isinstance(frame, Created):
        return tagged(CREATED, json(frame.created))
    if isinstance(frame, Exists):
        return tagged(EXISTS, json(frame.exists))
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    return tagged({"not_found": NOT_FOUND, "forbidden": FORBIDDEN}[frame])


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as what the tag promised."""
    tag, rest = split_tag(data)
    if tag == CREATED:
        return Created(created=parse(Lease, rest))
    if tag == NOT_FOUND:
        return "not_found"
    if tag == FORBIDDEN:
        return "forbidden"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    if tag == EXISTS:
        return Exists(exists=parse(Lease, rest))
    raise DecodeError("unexpected_tag", tag)
