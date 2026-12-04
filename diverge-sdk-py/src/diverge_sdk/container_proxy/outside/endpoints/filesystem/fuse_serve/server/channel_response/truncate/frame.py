"""What a server's channel response frame carries on a truncate channel of a
FUSE serve.

Ok, or why not. See `shared.containers.fuse.truncate.response.Frame`, named here
because this module is real: the path says this scope's answer lives
here, and it does."""

from __future__ import annotations

from diverge_sdk.shared.containers.fuse.truncate.response import (
    Frame as Frame,
    encode as encode,
    decode as decode,
)

__all__ = ["Frame", "encode", "decode"]
