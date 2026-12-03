"""What the proxy's response frames carry for a terminal: its output, as
`shared.containers.terminal` states it."""

from __future__ import annotations

from diverge_sdk.shared.containers.terminal.output import (
    Frame as Frame,
    FRAME as FRAME,
    Owned as Owned,
    Stdout as Stdout,
    Exited as Exited,
    Signaled as Signaled,
    ErrorVariant as ErrorVariant,
    encode as encode,
    decode as decode,
)

__all__ = ["Frame", "FRAME", "Owned", "Stdout", "Exited", "Signaled", "ErrorVariant", "encode", "decode"]
