"""What a client's response frame carries on a mcp list resources channel.

The answer to a resource listing. See
`shared.mcp.list_resources.response.Frame`. Named here because this module is real: the path says this
scope's answer lives here, and it does."""

from __future__ import annotations

from diverge_sdk.shared.mcp.list_resources.response.frame import (
    Frame as Frame,
    encode as encode,
    decode as decode,
)

__all__ = ["Frame", "encode", "decode"]
