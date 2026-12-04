"""What a server's channel response frame carries on a setattr channel of a
FUSE serve.

Ok, or why not. See `shared.containers.fuse.setattr.response.Frame`, named here
because this module is real: the path says this scope's answer lives
here, and it does."""

from __future__ import annotations

from diverge_sdk.shared.containers.fuse.setattr.response import (
    Frame as Frame,
    encode as encode,
    decode as decode,
)

__all__ = ["Frame", "encode", "decode"]
