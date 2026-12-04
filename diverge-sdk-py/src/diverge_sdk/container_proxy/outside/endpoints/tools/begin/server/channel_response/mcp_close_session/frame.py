"""What a server's response frame carries on a mcp close session channel.

The answer to a session close. See
`shared.mcp.close_session.response.Frame`. Named here because this module is real: the path says this
scope's answer lives here, and it does."""

from __future__ import annotations

from diverge_sdk.shared.mcp.close_session.response.frame import (
    Frame as Frame,
    encode as encode,
    decode as decode,
)

__all__ = ["Frame", "encode", "decode"]
