"""What a server's channel request frame carries for a write."""

from __future__ import annotations

from typing import TypeAlias

__all__ = ["Frame", "encode", "decode"]

Frame: TypeAlias = None
"""Send the content: what the proxy asks the server for, and the only
thing. A write cannot carry its own content, because only a responder
can finish a channel, so the bytes have to travel as responses on a
channel the proxy opened. Opened once the request is read, before
anything is written.

No tag and no id: one thing to ask for needs no discriminant, and the
scope IS the write, so a payload is nothing at all."""


def encode(frame: None = None) -> bytes:
    """Nothing at all: which scope it arrived on says which write."""
    del frame
    return b""


def decode(data: bytes) -> None:
    """Whatever bytes arrive are ignored: there are none to send, so a
    peer that sent some knows something this version does not."""
    del data
