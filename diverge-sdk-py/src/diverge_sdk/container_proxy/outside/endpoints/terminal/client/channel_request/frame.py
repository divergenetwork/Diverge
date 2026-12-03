"""What a client's channel request frame carries for a terminal: its
input, as `shared.containers.terminal` states it."""

from __future__ import annotations

from diverge_sdk.shared.containers.terminal.input import (
    CANCELS as CANCELS,
    INPUT as INPUT,
    Input as Frame,
    Resize as Resize,
    Stdin as Stdin,
    decode as decode,
    encode as encode,
)

__all__ = ["Frame", "INPUT", "Stdin", "Resize", "CANCELS", "encode", "decode"]
