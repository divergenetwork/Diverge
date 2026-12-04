"""Asking and reading the answer, in one call."""

from __future__ import annotations

from typing import Literal, TypeAlias

from diverge_sdk.wire.client.handle import Handle

from .... import _one_shot
from ..server import response
from . import request

__all__ = ["Outcome", "outcome", "Kinds", "ExecuteError", "execute"]

Outcome: TypeAlias = response.MergedVariant | response.Exists
"""A merge that left the image in the caller's Store: made by this merge
(`merged`), or owned already, by its digest (`exists`): the two answers
that are the image there, as their response variants."""

Kinds = Literal[
    "not_found", "platform_not_held", "platform_repeated", "insufficient_capacity", "unsupported", "provider"
]
"""The refusals this exchange is raised as, beside the absence of an
answer; `provider` carries the provider's error as `refusal`."""

ExecuteError = _one_shot.ExecuteError
"""Why the exchange did not succeed: the absence of an answer, or the
provider's refusal (see `Kinds`)."""


def outcome(frame: response.Frame) -> Outcome | None:
    """The `Outcome` a frame is, or `None` for a refusal or the
    provider's error."""
    if isinstance(frame, (response.MergedVariant, response.Exists)):
        return frame
    return None


def _settle(frame: response.Frame) -> _one_shot.Settled[Outcome] | _one_shot.Refused:
    if isinstance(frame, (response.MergedVariant, response.Exists)):
        return _one_shot.Settled(frame)
    if isinstance(frame, response.ErrorVariant):
        return _one_shot.Refused("provider", frame.error)
    return _one_shot.Refused(frame)


async def execute(handle: Handle, frame: request.Frame) -> Outcome:
    """Merge the platforms named into one new image: the `Outcome`, the
    image made or the digest owned already. Every other answer is raised
    as an `ExecuteError`, its kind the refusal's, or `provider` carrying
    the provider's error."""
    return await _one_shot.execute(handle, frame, request.encode, response.decode, _settle)
