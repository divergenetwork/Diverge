"""What a server's channel response frame carries on a truncate channel of a
container FUSE serve.

`Frame`: Ok, or why not. See `shared.containers.fuse.truncate.response.Frame`, which
this is: the same type rather than one of this module's own, because the
answer is the container's proxy's, relayed as it came."""

from __future__ import annotations

from diverge_sdk.shared.containers.fuse.truncate.response import (
    Frame as Frame,
    FRAME as FRAME,
    ErrorVariant as ErrorVariant,
    encode as encode,
    decode as decode,
)

__all__ = ["Frame", "FRAME", "ErrorVariant", "encode", "decode"]
