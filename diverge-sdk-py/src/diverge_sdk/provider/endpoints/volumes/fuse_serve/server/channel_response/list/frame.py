"""What the provider answers a FUSE serve's `list` ask: the same frame a
caller's own server answers a mount's, `shared.containers.fuse.list.response`,
since a FUSE serve answers a mount's asks as that server would."""

from diverge_sdk.shared.containers.fuse.list.response.frame import (
    Frame as Frame,
    FRAME as FRAME,
    Entries as Entries,
    ErrorVariant as ErrorVariant,
    encode as encode,
    decode as decode,
)

__all__ = ["Frame", "FRAME", "Entries", "ErrorVariant", "encode", "decode"]
