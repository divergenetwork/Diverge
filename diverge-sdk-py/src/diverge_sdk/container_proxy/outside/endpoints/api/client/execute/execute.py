"""Opening the scope."""

from __future__ import annotations

from diverge_sdk.container_proxy.outside.endpoints.frontend.client.execute.execute import open
from diverge_sdk.container_proxy.outside.endpoints.frontend.client.execute.execute_handle import ExecuteHandle
from diverge_sdk.container_proxy.outside.endpoints.frontend.client.execute.execute_stream import ExecuteStream
from diverge_sdk.shared.containers.api.request import Head
from diverge_sdk.wire.client.handle import Handle

from ..request import frame as request

__all__ = ["execute"]


async def execute(handle: Handle, head: Head) -> tuple[ExecuteStream, ExecuteHandle]:
    """Open an API request with `head`: the answer as a stream, and the
    handle that writes its body and cancels it. Letting go of the stream
    before its finish sends the cancel, which drops the request too."""
    return await open(handle, lambda: request.encode(head))
