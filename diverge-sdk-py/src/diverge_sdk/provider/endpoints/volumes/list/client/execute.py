"""Performing a listing, rather than describing it."""

from __future__ import annotations

from typing import Literal, TypeAlias

from diverge_sdk.wire.client.handle import Handle

from .... import _execute
from ..server import response
from . import channel_request, request

__all__ = ["Kinds", "ExecuteStream", "ExecuteStreamError", "Cancel", "execute"]

Kinds = Literal["unsupported", "already_open", "refused"]
"""The answers that end a listing as an error, beside the stream's own
kinds (`closed`, `frame`, `misrouted`, `response`)."""

ExecuteStream: TypeAlias = _execute.ExecuteStream[response.Frame]
"""The listing, one `response.Frame` per item, in the order the provider
sends them: every volume the caller has as added, the word that the
listing is whole, and from then on volumes added, changed and removed
as the caller creates, edits and deletes them. Ends at the provider's
finish, after the cancel or the connection ending; `unsupported`,
`already_open` and the provider's `error` (`refused`, its error the
`refusal`) end it as an `ExecuteStreamError`."""

ExecuteStreamError = _execute.ExecuteStreamError
"""Why the stream stopped short of the provider's finish: see
`Kinds`."""


class Cancel(_execute.Cancel):
    """The caller's word that it is done: sends the one channel request
    of a listing, after which the provider finishes the scope and the
    stream ends. A connection already gone takes the cancel nowhere."""

    __slots__ = ()

    def __init__(self, handle: Handle, scope: int) -> None:
        super().__init__(handle, scope, channel_request.encode("cancel"))


def _terminal(frame: response.Frame) -> _execute.Terminated | None:
    if isinstance(frame, str) and frame != "listed":
        return _execute.Terminated(frame)
    if isinstance(frame, response.ErrorVariant):
        return _execute.Terminated("refused", frame.error)
    return None


async def execute(handle: Handle, frame: request.Frame = None) -> tuple[ExecuteStream, Cancel]:
    """Ask the provider which volumes the caller has, and keep asking.

    Reads nothing before returning: the provider's first frame is the
    first volume added, the word that the listing is whole, or the
    error, and all of them are the stream's. A caller that wants the
    listing once reads to `listed` and cancels. The scope's inbox is
    closed, because the provider opens no channel on a listing. A
    request that would not send is the `send` `OpenError`."""
    scope = await _execute.open(handle, request.encode(frame))
    return _execute.ExecuteStream(scope, response.decode, _terminal), Cancel(handle, scope.scope)
