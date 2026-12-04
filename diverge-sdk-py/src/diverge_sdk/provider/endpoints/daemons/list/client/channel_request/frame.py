"""The one channel a client opens on a daemons list: the cancel."""

from __future__ import annotations

from typing import Literal

from diverge_sdk.wire import cancel
from diverge_sdk.wire.decode import DecodeError, split_tag

__all__ = ["Frame", "CANCELS", "encode", "decode"]

Frame = Literal["cancel"]
"""What a client asks the provider for while a daemons list is open: one thing,
`cancel`, tag `0`, carrying nothing. It needs no room and the provider
acts on it where it arrives, answering its channel with a bare finish
and sending nothing more on the scope but its finish; what was sent
before stands."""

_CANCEL = 0
"""Tag for `cancel`."""

CANCELS: cancel.Cancels = cancel.scope(_CANCEL)
"""What the request says of cancels (see `wire.cancel`): `cancel` ends
its scope, and none of its channels is cancelled apart from it."""


def encode(frame: Frame = "cancel") -> bytes:
    """One byte."""
    del frame
    return bytes((_CANCEL,))


def decode(data: bytes) -> Frame:
    """A channel request out of its bytes: the tag, and anything after it
    ignored."""
    tag, _ = split_tag(data)
    if tag != _CANCEL:
        raise DecodeError("unexpected_tag", tag)
    return "cancel"
