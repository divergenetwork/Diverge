"""What a client's response frame carries on a fuse truncate channel.

Ok, or why not. See `shared.containers.fuse.truncate.response.Frame`.

The shared frame, under this scope's path: the path says this scope's
answer lives here, and it does, rather than naming somewhere else and
hoping a reader follows."""

from __future__ import annotations

from diverge_sdk.shared.containers.fuse.truncate.response import (
    Frame,
    FRAME,
    ErrorVariant,
    encode,
    decode,
)

__all__ = [
    "Frame",
    "FRAME",
    "ErrorVariant",
    "encode",
    "decode",
]
