"""What a server's response frame carries for a FUSE mount.

`"ok"` once the mount is complete (the mount point made, the session
started, the path serving) and then the scope stays open for the
proxy's life; or an error with why not, then the finish: the path empty
or the root, a path the proxy already mounted, a mount point it could
not make, no FUSE on the host, a session that would not start. See
`shared.containers.fuse.ack.Frame`, named here because this module is
real: the path says this scope's answer lives here, and it does."""

from __future__ import annotations

from diverge_sdk.shared.containers.fuse.ack.frame import (
    Frame as Frame,
    FRAME as FRAME,
    ErrorVariant as ErrorVariant,
    encode as encode,
    decode as decode,
)

__all__ = ["Frame", "FRAME", "ErrorVariant", "encode", "decode"]
