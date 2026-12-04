"""What the provider answers a FUSE serve's `read` ask: the same frame a
caller's own server answers a mount's, `shared.containers.fuse.read.response`,
since a FUSE serve answers a mount's asks as that server would."""

from diverge_sdk.shared.containers.fuse.read.response.frame import (
    Frame as Frame,
    FRAME as FRAME,
    Present as Present,
    ErrorVariant as ErrorVariant,
    encode as encode,
    decode as decode,
)

__all__ = ["Frame", "FRAME", "Present", "ErrorVariant", "encode", "decode"]
