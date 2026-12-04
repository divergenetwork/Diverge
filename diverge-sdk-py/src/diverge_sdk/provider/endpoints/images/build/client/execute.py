"""Performing a build: opening the scope, and the build as it is told."""

from __future__ import annotations

from typing import Literal

from diverge_sdk.wire.client.handle import Handle

from .... import _execute
from ..server import response
from . import request

__all__ = ["Kinds", "ExecuteStream", "ExecuteStreamError", "execute"]

Kinds = Literal["insufficient_capacity", "context_held", "unsupported", "platform_unsupported", "refused"]
"""What ends the build short of the image, beside the machinery's kinds:
the four refusals, the protocol's defined answers, and the provider's
error, `refused`, its value the error's `refusal`."""

ExecuteStream = _execute.ExecuteStream
"""The build, one `response.Frame` per item, in the order the provider
sends them: zero or more `output` lines, then `built` or `exists`, then
the end. A refusal and the provider's error are the last thing, as an
`ExecuteStreamError` of its kind, with nothing after it."""

ExecuteStreamError = _execute.ExecuteStreamError
"""Why the stream stopped short of the image built: see `Kinds`."""


def _terminal(frame: response.Frame) -> _execute.Terminated | None:
    if isinstance(frame, response.ErrorVariant):
        return _execute.Terminated("refused", frame.error)
    if isinstance(frame, str):
        return _execute.Terminated(frame)
    return None


async def execute(handle: Handle, frame: request.Frame) -> _execute.ExecuteStream[response.Frame]:
    """Ask the provider to build the image, and read what the build says.

    Reads nothing before returning. The provider opens no channel on a
    build; the one a caller opens is its cancel, which the stream let go
    of before its finish (`close`, a loop left early) sends by itself,
    and the provider stops the build where it arrives. A scope that did
    not open is the `OpenError`."""
    scope = await _execute.open(handle, request.encode(frame))
    return _execute.ExecuteStream(scope, response.decode, _terminal)
