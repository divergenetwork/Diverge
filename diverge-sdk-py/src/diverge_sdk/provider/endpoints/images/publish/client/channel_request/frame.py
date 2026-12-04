"""What a client's channel request frame carries on a publish scope."""

from __future__ import annotations

from typing import Literal

from diverge_sdk.wire import cancel
from diverge_sdk.wire.decode import DecodeError, split_tag

__all__ = ["Frame", "CANCELS", "encode", "decode"]

Frame = Literal["cancel"]
"""What a client asks the provider for while a publish is under way.

| tag | asks for |
|-----|----------|
| `0` | `cancel` |

`cancel` carries nothing and is the scope's cancel (see `wire.cancel`):
it needs no room and never waits; the provider stops the publish where it
arrives and sends nothing more in the scope but this channel's bare
finish and the scope's finish; a cancel of a scope that has finished
changes nothing; and a client that lets go of the scope's answer before
its finish sends it by itself."""

_CANCEL = 0
"""Tag for `cancel`."""

CANCELS: cancel.Cancels = cancel.scope(_CANCEL)
"""What the request says of cancels: `cancel` ends its scope, and none
of its channels is cancelled apart from it."""


def encode(frame: Frame = "cancel") -> bytes:
    """One byte."""
    del frame
    return bytes((_CANCEL,))


def decode(data: bytes) -> Frame:
    """The tag read; anything after it is ignored rather than refused."""
    tag, _ = split_tag(data)
    if tag != _CANCEL:
        raise DecodeError("unexpected_tag", tag)
    return "cancel"
