"""What a client's response frame carries on a notifications channel.

One notification, or the error that ends them. See
`shared.mcp.notifications.response.Frame`.

The shared frame, under this scope's path: the path says this scope's
answer lives here, and it does, rather than naming somewhere else and
hoping a reader follows."""

from __future__ import annotations

from diverge_sdk.shared.mcp.notifications.response.frame import (
    Frame,
    FRAME,
    NotificationVariant,
    ErrorVariant,
    encode,
    decode,
)

__all__ = [
    "Frame",
    "FRAME",
    "NotificationVariant",
    "ErrorVariant",
    "encode",
    "decode",
]
