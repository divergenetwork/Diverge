"""What a server's response frame carries for a message."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "FRAME", "ErrorVariant", "encode", "decode"]


class ErrorVariant(Strict):
    """A failure. Tag `4`.

    The message was not delivered and will not be. See
    `shared.error.Error` for why it says so little."""

    error: shared_error.Error


Frame = Literal["delivered"] | Literal["not_listening"] | Literal["not_found"] | Literal["forbidden"] | ErrorVariant
"""A message's answer.

Exactly one of these per scope, before the finish that ends it, or
none at all: the client's cancel ends the scope where it arrives, with
the finish and no response before it, and nothing says whether the
receiver had taken the message. The answer comes when the fate is
known, which may be long after the ask: a message waits for a provider
with room, and then for the receiver's reader. A payload leads with
one byte saying which — `0` for `Delivered`, `1` for `NotListening`,
`2` for `NotFound`, `3` for `Forbidden`, `4` for `Error` — and only
the error carries anything after it.

# Forbidden

`Forbidden` is an answer every endpoint has: the account the request
is served for holds no grant allowing what the request asks over what
it names, and nothing was sent — here, no providers grant whose
`message` reaches a provider where the identity is listed. See
`grant`.

# As JSON

For a client that prints what the daemon answered: the variant, snake
case — `"delivered"`, `{"error":…}`. The wire is the tag byte and the
payload, never this."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

DELIVERED = 0
NOT_LISTENING = 1
NOT_FOUND = 2
FORBIDDEN = 3
ERROR = 4


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own JSON, if it has any."""
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    if frame == "delivered":
        return tagged(DELIVERED)
    if frame == "not_listening":
        return tagged(NOT_LISTENING)
    if frame == "not_found":
        return tagged(NOT_FOUND)
    return tagged(FORBIDDEN)


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as what the tag promised."""
    tag, rest = split_tag(data)
    if tag == DELIVERED:
        return "delivered"
    if tag == NOT_LISTENING:
        return "not_listening"
    if tag == NOT_FOUND:
        return "not_found"
    if tag == FORBIDDEN:
        return "forbidden"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)
