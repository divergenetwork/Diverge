"""What the provider asks for on a volume write: the content."""

from __future__ import annotations

from typing import TypeAlias

__all__ = ["Frame", "encode", "decode"]

Frame: TypeAlias = None
"""Send the content.

What the provider asks the client for, and the only thing: a write
cannot carry its own content, because only a responder can finish a
channel, so the bytes travel as responses on a channel the provider
opened. Opened once the volume is held, and before anything is
written. A struct with no members, no tag and no id: the scope IS the
write, so a payload is nothing at all. A unit struct: in its JSON form,
`null`."""


def encode(frame: Frame = None) -> bytes:
    """Nothing at all: which scope it arrived on says which write."""
    del frame
    return b""


def decode(data: bytes) -> Frame:
    """Whatever bytes arrive are ignored: there are none to send, so a
    peer that sent some knows something this version does not."""
    del data
    return None
