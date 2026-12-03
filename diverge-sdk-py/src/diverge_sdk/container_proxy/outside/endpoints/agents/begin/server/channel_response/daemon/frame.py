"""What a server's response frame carries on a daemon channel.

One client frame the program sent on the connection, on its way to the
daemon. See `shared.containers.daemon.client.Frame`. Named here because this module is real: the path says this
scope's answer lives here, and it does."""

from __future__ import annotations

from diverge_sdk.shared.containers.daemon.client.frame import (
    Frame as Frame,
    encode as encode,
    decode as decode,
)

__all__ = ["Frame", "encode", "decode"]
