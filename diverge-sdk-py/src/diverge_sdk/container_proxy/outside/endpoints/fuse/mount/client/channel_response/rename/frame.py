"""What a client's response frame carries on a rename channel.

Ok, or an error. See `shared.containers.fuse.rename.response.Frame`, named here
because this module is real: the path says this scope's answer lives
here, and it does."""

from __future__ import annotations

from diverge_sdk.shared.containers.fuse.rename.response import (
    Frame as Frame,
    encode as encode,
    decode as decode,
)

__all__ = ["Frame", "encode", "decode"]
