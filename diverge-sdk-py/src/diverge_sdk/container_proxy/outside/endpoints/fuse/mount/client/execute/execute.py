"""Opening the scope, and hearing that the mount is made."""

from __future__ import annotations

from diverge_sdk.shared.containers.fuse.ack import frame as ack
from diverge_sdk.shared.containers.fuse.entry import Kind
from diverge_sdk.wire.client.handle import Handle

from diverge_sdk.container_proxy.outside.client import _opening
from diverge_sdk.container_proxy.outside.client.asks import Asks
from ...server.channel_request import frame as channel_request
from ..request import frame as request
from .ask import Ask, from_frame
from .error import ExecuteError
from .execute_handle import ExecuteHandle

__all__ = ["execute"]


async def execute(handle: Handle, path: list[str], kind: Kind) -> tuple[ExecuteHandle, Asks[Ask]]:
    """Make one FUSE mount at `path`, of `kind`, and wait for the proxy to
    say it is made.

    Reads exactly one frame off the main stream before returning,
    because a mount is complete before the server goes on to the next
    step: `"ok"` is the mount made and the scope open for its life; an
    error is `refused`, the proxy's own words for why not; a finish first
    is `unanswered`. What comes back is the handle and the asks the mount
    will make."""
    try:
        scope = await _opening.open(handle, lambda: request.encode(request.Frame(path=path, kind=kind)))
        payload = _opening.answer(await scope.response_receiver.recv())
    except _opening.Failure as failure:
        raise ExecuteError(failure.kind) from failure.__cause__
    try:
        answer = ack.decode(payload)
    except Exception as cause:
        raise ExecuteError("response") from cause
    if isinstance(answer, ack.ErrorVariant):
        raise ExecuteError("refused", answer.error)
    if answer == "read_only":
        # A mount is not a mutation of anything a volume keeps; a proxy
        # that says so has misspoken, and the mount is not made.
        raise ExecuteError("refused", "read-only")
    return ExecuteHandle(handle, scope.scope), Asks(scope.request_receiver, _decode_ask)


def _decode_ask(payload: bytes) -> Ask:
    """The mount's asks, decoded into their owned form."""
    return from_frame(channel_request.decode(payload))
