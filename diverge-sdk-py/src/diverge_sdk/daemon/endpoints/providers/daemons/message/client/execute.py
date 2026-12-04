"""Sending the message and waiting for its fate, or stopping it."""

from __future__ import annotations

from typing import TypeAlias

from diverge_sdk.daemon.client import pending
from diverge_sdk.daemon.client.error import OpenError
from diverge_sdk.wire.client.handle import Handle

from ..server import response
from . import request

__all__ = ["OpenError", "Pending", "execute"]

Pending: TypeAlias = pending.Pending[response.Frame]
"""The answer not yet come: see `daemon.client.pending.Pending`."""


async def execute(handle: Handle, frame: request.Frame) -> Pending:
    """Send the message and hand back what waits for its fate: `Pending.wait`
    reads the one answer — see `response.Frame` — or `None`, the finish
    with nothing before it, after a cancel; `Pending.cancel` sends the
    cancel, and nothing says whether the receiver had taken the message."""
    return await pending.execute(handle, frame, request.encode, response.decode)
