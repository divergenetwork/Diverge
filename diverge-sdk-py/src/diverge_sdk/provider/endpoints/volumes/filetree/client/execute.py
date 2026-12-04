"""Performing the exchange: one request, one answer."""

from __future__ import annotations

from typing import Literal

from diverge_sdk.shared.filetree.response.node import Node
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


def _settle(frame: response.Frame) -> _one_shot.Settled[list[Node]] | _one_shot.Refused:
    if isinstance(frame, response.Tree):
        return _one_shot.Settled(frame.tree)
    if isinstance(frame, response.ErrorVariant):
        return _one_shot.Refused("provider", frame.error)
    return _one_shot.Refused(frame)


async def execute(handle: Handle, frame: request.Frame) -> list[Node]:
    """See what a volume holds: its tree, once, as a snapshot. The answer in
    hand, nothing is left to stop: the scope is let go of without a
    cancel.

    Every answer but the success is raised as an `ExecuteError`. There
    is no timeout: a provider that never answers is waited on until the
    connection ends."""
    return await _one_shot.execute(handle, frame, request.encode, response.decode, _settle)
