"""What a server's response frame carries on a mcp notifications channel.

A notification, as they come. See `shared.mcp.notifications.response.Frame`.

The shared type under this scope's own path, because this module is
real: the path says this scope's answer lives here, and it does."""

from diverge_sdk.shared.mcp.notifications.response.frame import FRAME, Frame, decode, encode

__all__ = ["Frame", "FRAME", "encode", "decode"]
