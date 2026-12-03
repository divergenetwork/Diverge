"""What a client's response frame carries on a fuse stat channel.

What the entry is, that there is nothing there, or an error. See
`shared.containers.fuse.stat.response.Frame`.

The shared frame, under this scope's path: the path says this scope's
answer lives here, and it does, rather than naming somewhere else and
hoping a reader follows."""

from __future__ import annotations

from diverge_sdk.shared.containers.fuse.stat.response.frame import (
    Frame,
    FRAME,
    Present,
    ErrorVariant,
    encode,
    decode,
)

__all__ = [
    "Frame",
    "FRAME",
    "Present",
    "ErrorVariant",
    "encode",
    "decode",
]
