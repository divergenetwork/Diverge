"""Performing an image listing: opening the scope, the stream of what
the provider sends, and the cancel that ends it."""

from __future__ import annotations

from typing import Literal

from diverge_sdk.wire.client.handle import Handle

from .... import _execute
from ..server import response
from . import channel_request, request

__all__ = ["Kinds", "ExecuteStream", "ExecuteStreamError", "Cancel", "execute"]

Kinds = Literal["unsupported", "already_open", "refused"]
"""What ends the listing as an error, beside the machinery's kinds: no
Store, a listing open already on this connection, or the provider's
error (its value the error's `refusal`). Each is the protocol's defined
answer, not a failure of the machinery."""

ExecuteStream = _execute.ExecuteStream
"""The listing, one `response.Frame` per item, in the order the
provider sends them: every image the caller owns `added`, `listed`, and
from then on every change. Ends at the provider's finish, after the
cancel or the connection ending; `unsupported`, `already_open` and the
provider's `error` end it as an `ExecuteStreamError` of those kinds,
with nothing after it."""

ExecuteStreamError = _execute.ExecuteStreamError
"""Why the stream stopped short of the provider's finish: see `Kinds`,
and `_execute.ExecuteStreamError` for the machinery's."""


class Cancel(_execute.Cancel):
    """The caller's word that it is done: the one channel request of a
    listing, after which the provider finishes the scope and the stream
    ends. A connection already gone takes the cancel nowhere."""

    __slots__ = ()

    def __init__(self, handle: Handle, scope: int) -> None:
        super().__init__(handle, scope, channel_request.encode("cancel"))


def _terminal(frame: response.Frame) -> _execute.Terminated | None:
    if frame == "unsupported" or frame == "already_open":
        return _execute.Terminated(frame)
    if isinstance(frame, response.ErrorVariant):
        return _execute.Terminated("refused", frame.error)
    return None


async def execute(
    handle: Handle, frame: request.Frame = None
) -> tuple[_execute.ExecuteStream[response.Frame], Cancel]:
    """Ask the provider which images the caller owns, and keep asking.

    Reads nothing before returning: the provider's first frame is the
    first image added, the word that the listing is whole, or a refusal,
    and all of them are the stream's. A caller that wants the listing
    once reads to `listed` and cancels. The scope's inbox is let go of,
    because the provider opens no channel on a listing. A scope that did
    not open is the `OpenError`."""
    scope = await _execute.open(handle, request.encode(frame))
    return _execute.ExecuteStream(scope, response.decode, _terminal), Cancel(handle, scope.scope)
