"""What a client's channel request frame carries for an image listing."""

from __future__ import annotations

from typing import Literal

from diverge_sdk.wire import cancel
from diverge_sdk.wire.decode import DecodeError, split_tag

__all__ = ["Frame", "CANCELS", "encode", "decode"]

Frame = Literal["cancel"]
"""What a caller asks a provider for while a listing is open: the one
thing, that it is done.

| tag | asks for |
|-----|----------|
| `0` | `cancel` |

`cancel` carries nothing and is the scope's cancel (see `wire.cancel`):
it needs no room, the provider acts on it where it arrives, this channel
is answered with a bare finish, and the scope's finish follows. The
listing has no end of its own, so this, the caller's connection ending,
and the provider's error are the only ends it has."""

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
    """The tag read; what follows it ignored."""
    tag, _ = split_tag(data)
    if tag != _CANCEL:
        raise DecodeError("unexpected_tag", tag)
    return "cancel"
