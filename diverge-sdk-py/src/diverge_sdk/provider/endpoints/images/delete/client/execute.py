"""Performing the exchange: one request, one answer."""

from __future__ import annotations

from typing import Literal

from diverge_sdk.wire.client.handle import Handle

from .... import _one_shot
from ..server import response
from . import request

__all__ = ["Kinds", "ExecuteError", "execute"]

Kinds = Literal["in_use", "platform_not_held", "unsupported", "provider"]
"""The refusals this exchange is raised as, beside the absence of an
answer: `in_use`, a running container of the caller runs the image;
`platform_not_held`; `unsupported`, no Store; `provider`, its error,
carried as `refusal`."""

ExecuteError = _one_shot.ExecuteError
"""Why the exchange did not succeed: the absence of an answer, or the
provider's refusal (see `Kinds`)."""


def _settle(frame: response.Frame) -> _one_shot.Settled[None] | _one_shot.Refused:
    if isinstance(frame, response.ErrorVariant):
        return _one_shot.Refused("provider", frame.error)
    if frame == "deleted":
        return _one_shot.Settled(None)
    return _one_shot.Refused(frame)


async def execute(handle: Handle, frame: request.Frame) -> None:
    """Destroy an image, or the platforms named of it. Returns once it is
    deleted; every other answer is raised as an `ExecuteError`."""
    await _one_shot.execute(handle, frame, request.encode, response.decode, _settle)
