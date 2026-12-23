"""What a server's response frame carries for an accounts agents renew."""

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
    "Renewed",
    "ErrorVariant",
    "RENEWED",
    "NOT_FOUND",
    "FORBIDDEN",
    "ERROR",
    "encode",
    "decode",
]


class Renewed(Strict):
    """The lease is renewed, and is when it now ends. Tag `0`."""

    renewed: Lease


class ErrorVariant(Strict):
    """A failure; nothing changed. See `shared.error.Error` for why it says
    so little. Tag `3`."""

    error: shared_error.Error


Frame = Renewed | Literal["not_found", "forbidden"] | ErrorVariant
"""A renew's answer: renewed, none such, forbidden, or a failure.

One question and one reply: exactly one of these per scope, before the
finish that ends it. A payload leads with one byte saying which (`0`
renewed, `1` not_found, `2` forbidden, `3` error) and the rest is that
variant's own JSON, where it has any.

`renewed`: the lease is renewed, and is when it now ends. `not_found`:
the account holds no such agent, or no account is the one named; nothing
changed.

`forbidden` is an answer every endpoint has: the account the request is
served for holds no grant allowing what the request asks over what it
names, and nothing changed (see `civilization.grant`). As JSON, for a client
that prints what the civilization answered: the variant, snake case, over its
payload (`{"error":...}`), and a bare variant the string alone
(`"not_found"`); the wire is the tag byte and the payload, never this."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

RENEWED = 0
"""Tag for `renewed`."""
NOT_FOUND = 1
"""Tag for `not_found`."""
FORBIDDEN = 2
"""Tag for `forbidden`."""
ERROR = 3
"""Tag for `error`."""


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own JSON, if it has any."""
    if isinstance(frame, Renewed):
        return tagged(RENEWED, json(frame.renewed))
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    return tagged({"not_found": NOT_FOUND, "forbidden": FORBIDDEN}[frame])


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as what the tag promised."""
    tag, rest = split_tag(data)
    if tag == RENEWED:
        return Renewed(renewed=parse(Lease, rest))
    if tag == NOT_FOUND:
        return "not_found"
    if tag == FORBIDDEN:
        return "forbidden"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
