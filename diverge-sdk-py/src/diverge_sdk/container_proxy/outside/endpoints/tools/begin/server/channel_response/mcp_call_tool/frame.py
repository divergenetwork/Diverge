"""What a server's response frame carries on a mcp call tool channel.

The answer to a tool call. See `shared.mcp.call_tool.response.Frame`. Named here because this module is real: the path says this
scope's answer lives here, and it does."""

from __future__ import annotations

from diverge_sdk.shared.mcp.call_tool.response.frame import (
    Frame as Frame,
    encode as encode,
    decode as decode,
)

__all__ = ["Frame", "encode", "decode"]
