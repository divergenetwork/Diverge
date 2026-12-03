"""What a client's channel request frame carries on a message scope."""

from __future__ import annotations

from typing import Literal

from diverge_sdk.wire import cancel
from diverge_sdk.wire.decode import DecodeError, split_tag

__all__ = ["Frame", "CANCELS", "encode", "decode"]

Frame = Literal["cancel"]
"""What a client asks the daemon for while a message is open.

A payload leads with one byte saying which, and the rest is that
variant's own bytes.

| tag | asks for |
|-----|----------|
| `0` | `Cancel` |

One: the scope's cancel.

`cancel`, tag `0`: Stop the message. Tag `0`.

Carries nothing — the variant is bare. It is the scope's cancel, as
`cancel` states one:

1. It needs no room, and never waits.
2. The daemon acts on it where it arrives: it stops delivering the
   message if it has not delivered it, and sends nothing more in the
   scope but this channel's finish, bare, and the scope's finish.
3. Nothing says whether the message was stopped or had already been
   delivered: a cancelled scope ends with its finishes either way.
4. A cancel of a scope that has finished changes nothing; a second
   cancel changes nothing either.
5. A client that lets go of the scope's answer before its finish sends
   it by itself."""

CANCEL = 0
"""Tag for `cancel`."""

CANCELS = cancel.scope(CANCEL)
"""What the request says of cancels: `cancel` ends its scope, and none
of its channels is cancelled apart from it."""


def encode(frame: Frame) -> bytes:
    """One byte, laid out by hand: one tag is not a shape a format would
    help with."""
    del frame
    return bytes((CANCEL,))


def decode(data: bytes) -> Frame:
    """The frame out of its payload: the tag alone, anything after it
    ignored rather than refused."""
    tag, _ = split_tag(data)
    if tag != CANCEL:
        raise DecodeError("unexpected_tag", tag)
    return "cancel"
