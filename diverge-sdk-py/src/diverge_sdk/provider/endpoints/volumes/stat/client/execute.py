"""Performing the exchange: one request, one answer."""

from __future__ import annotations

from typing import Literal

from diverge_sdk.wire.client.handle import Handle

from .... import _one_shot
from ..server import response
from . import request

__all__ = ["Kinds", "ExecuteError", "execute"]

Kinds = Literal["mounted", "fuse_served", "held", "unsupported", "provider"]
"""The provider's answers this exchange raises as an `ExecuteError`,
beside the absence of an answer (`send`, `request`, `closed`, `frame`,
`unanswered`, `misrouted`, `response`): each refusal by its own name,
and `provider`, the provider's error, carried as `refusal`."""

ExecuteError = _one_shot.ExecuteError
"""Why the exchange did not succeed: see `Kinds`."""


def _settle(frame: response.Frame) -> _one_shot.Settled[response.Stat] | _one_shot.Refused:
    if isinstance(frame, response.StatVariant):
        return _one_shot.Settled(frame.stat)
    if isinstance(frame, response.ErrorVariant):
        return _one_shot.Refused("provider", frame.error)
    return _one_shot.Refused(frame)


async def execute(handle: Handle, frame: request.Frame) -> response.Stat:
    """Examine one volume: what a listing says of it, how much of it is in
    use, and the hash of its content.

    Every answer but the success is raised as an `ExecuteError`. There
    is no timeout: a provider that never answers is waited on until the
    connection ends."""
    return await _one_shot.execute(handle, frame, request.encode, response.decode, _settle)
