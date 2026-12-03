"""`resources/list`, answered."""

from __future__ import annotations

from mcp_types import ListResourcesResult, ErrorData

from diverge_sdk.shared.mcp.list_resources.response import frame

from .answered import Item, Refusal

__all__ = ["McpListResources"]


def McpListResources(payload: bytes) -> Item[ListResourcesResult] | Refusal[ErrorData]:
    """The resource list, once; or the server's MCP error."""
    answer = frame.decode(payload)
    if isinstance(answer, frame.ResultVariant):
        return Item(answer.result)
    return Refusal(answer.error)
