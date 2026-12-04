"""What a client's response frame carries on a daemon channel.

One server frame the daemon sent on the connection, on its way to the
program. See `shared.containers.daemon.server.Frame`.

The shared frame, under this scope's path: the path says this scope's
answer lives here, and it does, rather than naming somewhere else and
hoping a reader follows."""

from __future__ import annotations

from diverge_sdk.shared.containers.daemon.server.frame import (
    Frame,
    Auth,
    Response,
    ResponseFinish,
    ChannelRequest,
    ChannelResponse,
    ChannelResponseFinish,
    Credit,
    encode,
    decode,
)

__all__ = [
    "Frame",
    "Auth",
    "Response",
    "ResponseFinish",
    "ChannelRequest",
    "ChannelResponse",
    "ChannelResponseFinish",
    "Credit",
    "encode",
    "decode",
]
