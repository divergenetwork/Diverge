"""What a client's response frame carries on a fuse list channel.

The directory's entries, that there is no such directory, or an error.
See `shared.containers.fuse.list.response.Frame`.

The shared frame, under this scope's path: the path says this scope's
answer lives here, and it does, rather than naming somewhere else and
hoping a reader follows."""

from __future__ import annotations

from diverge_sdk.shared.containers.fuse.list.response.frame import (
    Frame,
    FRAME,
    Entries,
    ErrorVariant,
    encode,
    decode,
)

__all__ = [
    "Frame",
    "FRAME",
    "Entries",
    "ErrorVariant",
    "encode",
    "decode",
]
