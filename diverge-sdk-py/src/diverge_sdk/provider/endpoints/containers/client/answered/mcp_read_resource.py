"""`resources/read`, answered."""

from __future__ import annotations

from mcp_types import ReadResourceResult, ErrorData

from diverge_sdk.shared.mcp.read_resource.response import frame

from .answered import Item, Refusal

__all__ = ["McpReadResource"]


def McpReadResource(payload: bytes) -> Item[ReadResourceResult] | Refusal[ErrorData]:
    """The resource's contents, once; or the server's MCP error."""
    answer = frame.decode(payload)
    if isinstance(answer, frame.ResultVariant):
        return Item(answer.result)
    return Refusal(answer.error)
