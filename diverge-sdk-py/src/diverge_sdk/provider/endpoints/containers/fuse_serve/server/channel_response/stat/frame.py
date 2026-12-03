"""What a server's channel response frame carries on a stat channel of a
container FUSE serve.

`Frame`: The attributes, that there is nothing there, or an error. See `shared.containers.fuse.stat.response.Frame`, which
this is: the same type rather than one of this module's own, because the
answer is the container's proxy's, relayed as it came."""

from __future__ import annotations

from diverge_sdk.shared.containers.fuse.stat.response import (
    Frame as Frame,
    FRAME as FRAME,
    Present as Present,
    ErrorVariant as ErrorVariant,
    encode as encode,
    decode as decode,
)

__all__ = ["Frame", "FRAME", "Present", "ErrorVariant", "encode", "decode"]
