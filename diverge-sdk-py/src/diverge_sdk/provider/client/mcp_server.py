"""The caller's MCP servers, as one server the container calls."""

from __future__ import annotations

from collections.abc import AsyncIterable
from typing import Protocol

from diverge_sdk.shared.mcp.call_tool import request as call_tool_request
from diverge_sdk.shared.mcp.call_tool import response as call_tool_response
from diverge_sdk.shared.mcp.list_resources import request as list_resources_request
from diverge_sdk.shared.mcp.list_resources import response as list_resources_response
from diverge_sdk.shared.mcp.list_tools import request as list_tools_request
from diverge_sdk.shared.mcp.list_tools import response as list_tools_response
from diverge_sdk.shared.mcp.notifications import response as notifications_response
from diverge_sdk.shared.mcp.read_resource import request as read_resource_request
from diverge_sdk.shared.mcp.read_resource import response as read_resource_response

__all__ = ["McpServer"]


class McpServer(Protocol):
    """The five MCP exchanges a container makes outward, answered by the
    caller: the agent's tool calls go to servers that live with the
    caller, and this is how they are reached.

    One logical server: however many the caller aggregates behind it,
    the container sees one tool list and one resource list. Four
    exchanges are answered once, each with its response frame: the
    `ResultVariant`, or the server's `ErrorVariant` (the Rust's `Ok` and
    `Err`); notifications is a stream the caller pushes for as long as
    the container listens, whose `ErrorVariant` is the last thing it
    says. An `ErrorData` is an MCP error relayed as MCP says it (`-32601`
    is "no such tool", `-32602` "the arguments were wrong") and is not
    this package's `shared.error.Error`. A method that raises answers an
    internal error (`-32603`) with its words."""

    async def list_tools(self, params: list_tools_request.Request) -> list_tools_response.Frame:
        """`tools/list`."""
        ...

    async def list_resources(self, params: list_resources_request.Request) -> list_resources_response.Frame:
        """`resources/list`."""
        ...

    async def call_tool(self, params: call_tool_request.Request) -> call_tool_response.Frame:
        """`tools/call`."""
        ...

    async def read_resource(self, params: read_resource_request.Request) -> read_resource_response.Frame:
        """`resources/read`."""
        ...

    async def notifications(self) -> AsyncIterable[notifications_response.Frame]:
        """The notification stream, opened for one channel: everything the
        servers say on their own account, for as long as it lives; an
        `ErrorVariant` is the last thing it says."""
        ...
