"""What the proxy's response frames carry for an exec: the command's
stream, as `shared.containers.exec` states it."""

from __future__ import annotations

from diverge_sdk.shared.containers.exec.response.frame import (
    Frame as Frame,
    FRAME as FRAME,
    Owned as Owned,
    Stdout as Stdout,
    Stderr as Stderr,
    Exited as Exited,
    Signaled as Signaled,
    ErrorVariant as ErrorVariant,
    encode as encode,
    decode as decode,
)

__all__ = ["Frame", "FRAME", "Owned", "Stdout", "Stderr", "Exited", "Signaled", "ErrorVariant", "encode", "decode"]
