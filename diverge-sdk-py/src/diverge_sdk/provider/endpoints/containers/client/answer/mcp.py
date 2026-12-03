"""The container's tool calls outward, to the caller's MCP servers."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable
from typing import TypeVar

from mcp_types import ErrorData

from diverge_sdk.provider.client.mcp_server import McpServer
from diverge_sdk.shared.mcp.call_tool import request as call_tool_request
from diverge_sdk.shared.mcp.call_tool import response as call_tool_response
from diverge_sdk.shared.mcp.list_resources import request as list_resources_request
from diverge_sdk.shared.mcp.list_resources import response as list_resources_response
from diverge_sdk.shared.mcp.list_tools import request as list_tools_request
from diverge_sdk.shared.mcp.list_tools import response as list_tools_response
from diverge_sdk.shared.mcp.notifications import response as notifications_response
from diverge_sdk.shared.mcp.read_resource import request as read_resource_request
from diverge_sdk.shared.mcp.read_resource import response as read_resource_response
from diverge_sdk.wire.client.handle import Handle

from ..encoders import encoded
from .send import Stop, answer_over, finish, respond

__all__ = ["list_tools", "list_resources", "call_tool", "read_resource", "notifications"]

F = TypeVar("F")

_INTERNAL = -32603
"""JSON-RPC's internal error: what a server that raised answers."""


def _internal(error: Exception) -> ErrorData:
    """A raised error as an MCP internal error."""
    return ErrorData(code=_INTERNAL, message=str(error))


async def _once(
    handle: Handle,
    scope: int,
    channel: int,
    call: Callable[[], Awaitable[F]],
    failed: Callable[[ErrorData], F],
    encode: Callable[[F], bytes],
) -> None:
    """One frame (the result, or the server's error) then the finish. A
    server that raises answers an internal error."""
    try:
        frame = await call()
    except Exception as error:
        frame = failed(_internal(error))
    await respond(handle, scope, channel, encoded(encode, frame))
    await finish(handle, scope, channel)


async def list_tools(
    handle: Handle, scope: int, channel: int, params: list_tools_request.Request, server: McpServer
) -> None:
    """`tools/list`: one frame, then the finish."""
    await _once(
        handle,
        scope,
        channel,
        lambda: server.list_tools(params),
        lambda error: list_tools_response.ErrorVariant(error=error),
        list_tools_response.encode,
    )


async def list_resources(
    handle: Handle, scope: int, channel: int, params: list_resources_request.Request, server: McpServer
) -> None:
    """`resources/list`: one frame, then the finish."""
    await _once(
        handle,
        scope,
        channel,
        lambda: server.list_resources(params),
        lambda error: list_resources_response.ErrorVariant(error=error),
        list_resources_response.encode,
    )


async def call_tool(
    handle: Handle, scope: int, channel: int, params: call_tool_request.Request, server: McpServer
) -> None:
    """`tools/call`: one frame, then the finish."""
    await _once(
        handle,
        scope,
        channel,
        lambda: server.call_tool(params),
        lambda error: call_tool_response.ErrorVariant(error=error),
        call_tool_response.encode,
    )


async def read_resource(
    handle: Handle, scope: int, channel: int, params: read_resource_request.Request, server: McpServer
) -> None:
    """`resources/read`: one frame, then the finish."""
    await _once(
        handle,
        scope,
        channel,
        lambda: server.read_resource(params),
        lambda error: read_resource_response.ErrorVariant(error=error),
        read_resource_response.encode,
    )


async def notifications(handle: Handle, scope: int, channel: int, server: McpServer) -> None:
    """One frame per notification for as long as the servers speak and
    the scope is open; an error is the last frame; then the finish. The
    scope's end ends it, however quiet the servers are, and the servers'
    stream is let go of."""
    stream = aiter(await server.notifications())
    loop = asyncio.get_running_loop()
    over = loop.create_task(answer_over(handle, scope, channel))
    try:
        while True:
            following = loop.create_task(_next(stream))
            await asyncio.wait((following, over), return_when=asyncio.FIRST_COMPLETED)
            if not following.done():
                following.cancel()
                raise Stop()
            got = following.result()
            if got is None:
                break
            frame = got[0]
            await respond(handle, scope, channel, encoded(notifications_response.encode, frame))
            if isinstance(frame, notifications_response.ErrorVariant):
                break
    finally:
        over.cancel()
        closing = getattr(stream, "aclose", None)
        if closing is not None:
            await closing()
    await finish(handle, scope, channel)


async def _next(stream: AsyncIterator[notifications_response.Frame]) -> tuple[notifications_response.Frame] | None:
    """The next frame, boxed, or `None` at the end."""
    try:
        return (await anext(stream),)
    except StopAsyncIteration:
        return None
