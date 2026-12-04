"""What a server's response frame carries on a FUSE mount channel.

`mounted` once the mount is serving; `overlaps`, `taken` or
`unsupported` for a request the provider refuses on its own account,
without asking the proxy; `error` for one the proxy refused, in its
words: exactly one, then the finish, and a `mounted` before any ask of
the id. See `shared.containers.fuse_mount.response.Frame`.

The shared frame, under this scope's path: the path says this scope's
answer lives here, and it does, rather than naming somewhere else and
hoping a reader follows."""

from __future__ import annotations

from diverge_sdk.shared.containers.fuse_mount.response.frame import (
    Frame,
    FRAME,
    ErrorVariant,
    MOUNTED,
    OVERLAPS,
    TAKEN,
    ERROR,
    encode,
    decode,
)

__all__ = [
    "Frame",
    "FRAME",
    "ErrorVariant",
    "MOUNTED",
    "OVERLAPS",
    "TAKEN",
    "ERROR",
    "encode",
    "decode",
]
