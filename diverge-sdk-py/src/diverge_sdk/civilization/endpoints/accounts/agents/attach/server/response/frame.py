"""What a server's response frame carries for an accounts agents attach."""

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
    "ATTACHED",
    "NOT_FOUND",
    "FORBIDDEN",
    "ERROR",
    "NO_TOOL",
    "encode",
    "decode",
]


class ErrorVariant(Strict):
    """A failure; nothing changed. See `shared.error.Error` for why it says
    so little. Tag `3`."""

    error: shared_error.Error


Frame = Literal["attached", "not_found", "forbidden", "no_tool"] | ErrorVariant
"""An attach's answer: attached, none such, forbidden, a failure, or
no such tool.

One question and one reply: exactly one of these per scope, before the
finish that ends it. A payload leads with one byte saying which (`0`
attached, `1` not_found, `2` forbidden, `3` error, `4` no_tool) and the
rest is that variant's own JSON, where it has any.

`attached`: the tool is attached to the agent. `no_tool`: no tool
template is the one named, or its tool is one agent's own and is served
to no connect; nothing changed. `not_found`: the account holds no such
agent, or no account is the one named; nothing changed.

`forbidden` is an answer every endpoint has: the account the request is
served for holds no grant allowing what the request asks over what it
names, and nothing changed (see `civilization.grant`). As JSON, for a client
that prints what the civilization answered: the variant, snake case, over its
payload (`{"error":...}`), and a bare variant the string alone
(`"not_found"`); the wire is the tag byte and the payload, never this."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

ATTACHED = 0
"""Tag for `attached`."""
NOT_FOUND = 1
"""Tag for `not_found`."""
FORBIDDEN = 2
"""Tag for `forbidden`."""
ERROR = 3
"""Tag for `error`."""
NO_TOOL = 4
"""Tag for `no_tool`."""


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own JSON, if it has any."""
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    return tagged({"attached": ATTACHED, "not_found": NOT_FOUND, "forbidden": FORBIDDEN, "no_tool": NO_TOOL}[frame])


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as what the tag promised."""
    tag, rest = split_tag(data)
    if tag == ATTACHED:
        return "attached"
    if tag == NOT_FOUND:
        return "not_found"
    if tag == FORBIDDEN:
        return "forbidden"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    if tag == NO_TOOL:
        return "no_tool"
    raise DecodeError("unexpected_tag", tag)
