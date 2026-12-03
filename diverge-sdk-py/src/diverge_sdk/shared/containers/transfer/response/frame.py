"""The file is at the destination."""

from __future__ import annotations

from typing import TypeAlias

__all__ = ["Frame", "encode", "decode"]

Frame: TypeAlias = None
"""The file landed in the other container. It carries nothing, because
saying so IS the whole message: no fields, and no bytes on the wire
either. The endpoints that allow a transfer to fail wrap this in an enum
of their own, and that enum's tag does the discriminating.

A partial transfer leaves nothing at the destination: the write into
the other container holds what a `write_path` holds, the old file, then
nothing, then the new one, never a prefix of the new one."""


def encode(frame: None = None) -> bytes:
    """No bytes."""
    del frame
    return b""


def decode(data: bytes) -> None:
    """Whatever bytes arrive are ignored: there are none to send, so a
    peer that sent some knows something this version does not, and
    leaving room for it is cheaper than refusing it."""
    del data
