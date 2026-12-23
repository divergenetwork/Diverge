"""What a server's response frame carries for an accounts agents detach."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = [
    "Frame",
    "FRAME",
    "ErrorVariant",
    "DETACHED",
    "NOT_FOUND",
    "FORBIDDEN",
    "ERROR",
    "HELD",
    "encode",
    "decode",
]


class ErrorVariant(Strict):
    """A failure; nothing changed. See `shared.error.Error` for why it says
    so little. Tag `3`."""

    error: shared_error.Error


Frame = Literal["detached", "not_found", "forbidden", "held"] | ErrorVariant
"""A detach's answer: detached, none such, forbidden, a failure, or
held.

One question and one reply: exactly one of these per scope, before the
finish that ends it. A payload leads with one byte saying which (`0`
detached, `1` not_found, `2` forbidden, `3` error, `4` held) and the
rest is that variant's own JSON, where it has any.

`detached`: the tool is detached from the agent, and every connect held
for the agent on it ended. `held`: a connect for the agent holds the
tool; nothing changed. Ask again once the hold is let go. `not_found`:
the account holds no such agent, or no account is the one named; nothing
changed.

`forbidden` is an answer every endpoint has: the account the request is
served for holds no grant allowing what the request asks over what it
names, and nothing changed (see `civilization.grant`). As JSON, for a client
that prints what the civilization answered: the variant, snake case, over its
payload (`{"error":...}`), and a bare variant the string alone
(`"not_found"`); the wire is the tag byte and the payload, never this."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

DETACHED = 0
"""Tag for `detached`."""
NOT_FOUND = 1
"""Tag for `not_found`."""
FORBIDDEN = 2
"""Tag for `forbidden`."""
ERROR = 3
"""Tag for `error`."""
HELD = 4
"""Tag for `held`."""


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own JSON, if it has any."""
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    return tagged({"detached": DETACHED, "not_found": NOT_FOUND, "forbidden": FORBIDDEN, "held": HELD}[frame])


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as what the tag promised."""
    tag, rest = split_tag(data)
    if tag == DETACHED:
        return "detached"
    if tag == NOT_FOUND:
        return "not_found"
    if tag == FORBIDDEN:
        return "forbidden"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    if tag == HELD:
        return "held"
    raise DecodeError("unexpected_tag", tag)
