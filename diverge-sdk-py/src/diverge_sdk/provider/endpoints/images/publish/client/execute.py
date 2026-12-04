"""Performing a publish: opening the scope, and the publish as it is
told."""

from __future__ import annotations

from typing import Literal

from diverge_sdk.wire.client.handle import Handle

from .... import _execute
from ..server import response
from . import request

__all__ = ["Kinds", "ExecuteStream", "ExecuteStreamError", "execute"]

Kinds = Literal[
    "not_found", "incomplete", "registry_unlisted", "malformed", "unauthorized", "denied", "unsupported", "refused"
]
"""What ends the publish short of the image, beside the machinery's
kinds: the seven refusals, and the provider's error, `refused`, its value
the error's `refusal`."""

ExecuteStream = _execute.ExecuteStream
"""The publish, one `response.Frame` per item, in the order the provider
sends them: zero or more `blob` frames uploaded, then `published`, then
the end. A refusal and the provider's error are the last thing, as an
`ExecuteStreamError` of its kind, with nothing after it."""

ExecuteStreamError = _execute.ExecuteStreamError
"""Why the stream stopped short of the image published: see `Kinds`."""


def _terminal(frame: response.Frame) -> _execute.Terminated | None:
    if isinstance(frame, response.ErrorVariant):
        return _execute.Terminated("refused", frame.error)
    if isinstance(frame, str):
        return _execute.Terminated(frame)
    return None


async def execute(handle: Handle, frame: request.Frame) -> _execute.ExecuteStream[response.Frame]:
    """Ask the provider to publish the image, and read what the publish
    says. Reads nothing before returning. The provider opens no channel
    on a publish; the one a caller opens is its cancel, which the stream
    let go of before its finish sends by itself, and the provider stops
    the publish where it arrives."""
    scope = await _execute.open(handle, request.encode(frame))
    return _execute.ExecuteStream(scope, response.decode, _terminal)
