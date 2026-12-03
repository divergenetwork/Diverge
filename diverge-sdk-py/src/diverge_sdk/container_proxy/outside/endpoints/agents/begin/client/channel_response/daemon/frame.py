"""What a client's response frame carries on a daemon channel.

One server frame the daemon sent on the connection, on its way to the
program. See `shared.containers.daemon.server.Frame`. Named here because this module is real: the path says this
scope's answer lives here, and it does."""

from __future__ import annotations

from diverge_sdk.shared.containers.daemon.server.frame import (
    Frame as Frame,
    encode as encode,
    decode as decode,
)

__all__ = ["Frame", "encode", "decode"]
