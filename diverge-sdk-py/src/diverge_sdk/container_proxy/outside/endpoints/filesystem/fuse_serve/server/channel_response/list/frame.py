"""What a server's channel response frame carries on a list channel of a
FUSE serve.

The entries, that there is no such directory, or an error. See `shared.containers.fuse.list.response.Frame`, named here
because this module is real: the path says this scope's answer lives
here, and it does."""

from __future__ import annotations

from diverge_sdk.shared.containers.fuse.list.response.frame import (
    Frame as Frame,
    encode as encode,
    decode as decode,
)

__all__ = ["Frame", "encode", "decode"]
