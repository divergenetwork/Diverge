"""The one channel the provider opens on a connect."""

from __future__ import annotations

from typing import TypeAlias

__all__ = ["Frame", "encode", "decode"]

Frame: TypeAlias = None
"""The channel the connector's frames go out on: the provider opens it
once the connection is open, carrying nothing, and the connector answers
it with its client frames, one each, and finishes it to hang up. A unit
struct: no bytes at all, and in its JSON form `null`."""


def encode(frame: Frame = None) -> bytes:
    """Nothing."""
    del frame
    return b""


def decode(data: bytes) -> Frame:
    """Anything at all: the channel carries nothing to read."""
    del data
    return None
