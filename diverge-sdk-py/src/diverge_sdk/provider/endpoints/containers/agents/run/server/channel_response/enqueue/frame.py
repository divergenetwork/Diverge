"""What a server's response frame carries on a enqueue channel.

The enqueued message's fate. See
`shared.containers.enqueue.response.Frame`.

The shared frame, under this scope's path: the path says this scope's
answer lives here, and it does, rather than naming somewhere else and
hoping a reader follows."""

from __future__ import annotations

from diverge_sdk.shared.containers.enqueue.response.frame import (
    Frame,
    FRAME,
    ErrorVariant,
    encode,
    decode,
)

__all__ = [
    "Frame",
    "FRAME",
    "ErrorVariant",
    "encode",
    "decode",
]
