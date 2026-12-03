"""What a server's channel response frame carries on a list channel of a
container FUSE serve.

`Frame`: The entries, that there is no such directory, or an error. See `shared.containers.fuse.list.response.Frame`, which
this is: the same type rather than one of this module's own, because the
answer is the container's proxy's, relayed as it came."""

from __future__ import annotations

from diverge_sdk.shared.containers.fuse.list.response import (
    Frame as Frame,
    FRAME as FRAME,
    Entries as Entries,
    ErrorVariant as ErrorVariant,
    encode as encode,
    decode as decode,
)

__all__ = ["Frame", "FRAME", "Entries", "ErrorVariant", "encode", "decode"]
