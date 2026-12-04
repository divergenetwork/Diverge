"""What a server's channel response frame carries on a stat channel of a
FUSE serve.

The attributes, that there is nothing there, or an error. See `shared.containers.fuse.stat.response.Frame`, named here
because this module is real: the path says this scope's answer lives
here, and it does."""

from __future__ import annotations

from diverge_sdk.shared.containers.fuse.stat.response.frame import (
    Frame as Frame,
    encode as encode,
    decode as decode,
)

__all__ = ["Frame", "encode", "decode"]
