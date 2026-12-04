"""What a client's channel request frame carries for an exec: the
cancel."""

from __future__ import annotations

from typing import TypeAlias

from diverge_sdk.wire import cancel as wire_cancel

__all__ = ["Frame", "CANCELS", "encode", "decode"]

Frame: TypeAlias = None
"""Cancel the command, killing its process group. Nothing in it: any
channel request on an exec scope is the cancel, and the scope's finish
answers it."""

CANCELS: wire_cancel.Cancels = wire_cancel.any()
"""What the request says of cancels: any channel request on its scope is
the scope's cancel, and its payload is nothing."""


def encode(frame: None = None) -> bytes:
    """Nothing to write."""
    del frame
    return b""


def decode(data: bytes) -> None:
    """Nothing to read."""
    del data
