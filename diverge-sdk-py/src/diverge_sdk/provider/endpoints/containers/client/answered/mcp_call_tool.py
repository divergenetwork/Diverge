"""`tools/call`, answered."""

from __future__ import annotations

from mcp_types import CallToolResult, ErrorData

from diverge_sdk.shared.mcp.call_tool.response import frame

from .answered import Item, Refusal

__all__ = ["McpCallTool"]


def McpCallTool(payload: bytes) -> Item[CallToolResult] | Refusal[ErrorData]:
    """The tool's result, once; or the server's MCP error."""
    answer = frame.decode(payload)
    if isinstance(answer, frame.ResultVariant):
        return Item(answer.result)
    return Refusal(answer.error)
