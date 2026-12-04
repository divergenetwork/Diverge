"""What the provider answers a FUSE serve's `mkdir` ask: the same frame a
caller's own server answers a mount's, `shared.containers.fuse.mkdir.response`,
since a FUSE serve answers a mount's asks as that server would."""

from diverge_sdk.shared.containers.fuse.mkdir.response import (
    Frame as Frame,
    FRAME as FRAME,
    ErrorVariant as ErrorVariant,
    encode as encode,
    decode as decode,
)

__all__ = ["Frame", "FRAME", "ErrorVariant", "encode", "decode"]
