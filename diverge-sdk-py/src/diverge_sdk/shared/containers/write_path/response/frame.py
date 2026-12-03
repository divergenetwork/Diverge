"""What a response frame carries on a write path channel."""

from __future__ import annotations

from typing import TypeAlias

__all__ = ["Frame", "encode", "decode"]

Frame: TypeAlias = None
"""The file landed. It carries nothing, because saying so IS the whole
message: no fields, and no bytes on the wire either.

Failing is not this type's business: the endpoints that allow a write
to fail wrap this in an enum of their own, and that enum's tag does the
discriminating. A partial write leaves nothing at the destination: a
provider writes to a temporary in the destination's own directory and
renames it into place."""


def encode(frame: None = None) -> bytes:
    """No bytes."""
    del frame
    return b""


def decode(data: bytes) -> None:
    """Whatever bytes arrive are ignored: there are none to send, so a
    peer that sent some knows something this version does not, and
    leaving room for it is cheaper than refusing it."""
    del data
