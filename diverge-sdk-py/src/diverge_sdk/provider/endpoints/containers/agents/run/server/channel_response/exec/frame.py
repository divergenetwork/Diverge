"""What a server's response frame carries on an exec channel.

One frame of a command's stream, as `shared.containers.exec.response`
states it, relayed from the proxy as it is: the same frame on every
scope that runs a command.

The shared frame, under this scope's path: the path says this scope's
answer lives here, and it does, rather than naming somewhere else and
hoping a reader follows."""

from __future__ import annotations

from diverge_sdk.shared.containers.exec.response.frame import (
    Frame,
    FRAME,
    Owned,
    Stdout,
    Stderr,
    Exited,
    Signaled,
    ErrorVariant,
    STDOUT,
    STDERR,
    EXITED,
    SIGNALED,
    ERROR,
    encode,
    decode,
    base64,
)

__all__ = [
    "Frame",
    "FRAME",
    "Owned",
    "Stdout",
    "Stderr",
    "Exited",
    "Signaled",
    "ErrorVariant",
    "STDOUT",
    "STDERR",
    "EXITED",
    "SIGNALED",
    "ERROR",
    "encode",
    "decode",
    "base64",
]
