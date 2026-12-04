"""What a server's response frame carries on a postgres channel.

pgwire as the container's driver wrote it, on its way to the caller's
database. See `shared.containers.postgres.response.Frame`. Named here because this module is real: the path says this
scope's answer lives here, and it does."""

from __future__ import annotations

from diverge_sdk.shared.containers.postgres.response.frame import (
    Frame as Frame,
    encode as encode,
    decode as decode,
)

__all__ = ["Frame", "encode", "decode"]
