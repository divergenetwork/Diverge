"""What a client's channel request frame carries on a write scope."""

from __future__ import annotations

from typing import Literal, TypeAlias

from diverge_sdk.wire import cancel as wire_cancel
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

__all__ = ["Frame", "CANCELS", "encode", "decode"]

Frame: TypeAlias = Literal["cancel"]
"""What a client asks the proxy for while a write is under way. A
payload leads with one byte saying which.

| tag | asks for |
|-----|----------|
| `0` | `"cancel"` |

`"cancel"` stops the write. It carries nothing, and is the scope's
cancel, as `wire.cancel` states one:

1. It needs no room, and never waits.
2. The proxy acts on it where it arrives: it stops the write, and
   sends nothing more in the scope but this channel's finish, bare, and
   the scope's finish. Frames it had already sent precede them, since a
   cancel is a request and not a recall.
3. A cancel of a scope that has finished changes nothing; a second
   cancel changes nothing either.
4. A client that lets go of the scope's answer before its finish sends
   it by itself."""

_CANCEL = 0

CANCELS: wire_cancel.Cancels = wire_cancel.scope(_CANCEL)
"""What the request says of cancels: `"cancel"` ends its scope, and none
of its channels is cancelled apart from it."""


def encode(frame: Frame = "cancel") -> bytes:
    """One byte, laid out by hand."""
    del frame
    return tagged(_CANCEL)


def decode(data: bytes) -> Frame:
    """The ask out of its payload: no bytes is `empty`, another tag
    `unexpected_tag`. Anything after the tag is ignored rather than
    refused: nothing is defined to follow one, and leaving room for it
    is cheaper than rejecting a request whose whole meaning already
    arrived."""
    tag, _ = split_tag(data)
    if tag != _CANCEL:
        raise DecodeError("unexpected_tag", tag)
    return "cancel"
