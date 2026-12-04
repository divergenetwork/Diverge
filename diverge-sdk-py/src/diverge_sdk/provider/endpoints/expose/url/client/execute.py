"""Asking for the base URL."""

from __future__ import annotations

from typing import Literal

from diverge_sdk.wire.client.handle import Handle

from diverge_sdk.provider.endpoints import _one_shot
from ..server import response
from . import request

__all__ = ["ExecuteError", "Kinds", "execute"]

Kinds = Literal["unsupported"]
"""The refusal this exchange is raised as, beside the absence of an
answer: the provider does not expose."""

ExecuteError = _one_shot.ExecuteError
"""An expose url that did not produce a base URL: the absence of an
answer, or `unsupported`."""


def _settle(frame: response.Frame) -> _one_shot.Settled[str] | _one_shot.Refused:
    if isinstance(frame, response.UrlVariant):
        return _one_shot.Settled(frame.url.url)
    return _one_shot.Refused("unsupported")


async def execute(handle: Handle) -> str:
    """Ask the provider for the base URL of this connection's identity.

    The request goes out, and the scope's first frame decides: the base
    URL, the refusal of a provider that does not expose (the
    `unsupported` `ExecuteError`), or a finish with nothing before it
    (`unanswered`). The finish that follows the answer is not read."""
    return await _one_shot.execute(handle, None, request.encode, response.decode, _settle)
