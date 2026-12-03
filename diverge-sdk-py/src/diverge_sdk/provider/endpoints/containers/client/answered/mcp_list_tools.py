"""`tools/list`, answered."""

from __future__ import annotations

from mcp_types import ListToolsResult, ErrorData

from diverge_sdk.shared.mcp.list_tools.response import frame

from .answered import Item, Refusal

__all__ = ["McpListTools"]


def McpListTools(payload: bytes) -> Item[ListToolsResult] | Refusal[ErrorData]:
    """The tool list, once; or the server's MCP error."""
    answer = frame.decode(payload)
    if isinstance(answer, frame.ResultVariant):
        return Item(answer.result)
    return Refusal(answer.error)
