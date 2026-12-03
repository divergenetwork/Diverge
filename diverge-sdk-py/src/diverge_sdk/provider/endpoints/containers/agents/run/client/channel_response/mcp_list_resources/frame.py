"""What a client's response frame carries on a resource listing channel.

The answer to a resource listing. See
`shared.mcp.list_resources.response.Frame`.

The shared frame, under this scope's path: the path says this scope's
answer lives here, and it does, rather than naming somewhere else and
hoping a reader follows."""

from __future__ import annotations

from diverge_sdk.shared.mcp.list_resources.response.frame import (
    Frame,
    FRAME,
    ResultVariant,
    ErrorVariant,
    encode,
    decode,
)

__all__ = [
    "Frame",
    "FRAME",
    "ResultVariant",
    "ErrorVariant",
    "encode",
    "decode",
]
