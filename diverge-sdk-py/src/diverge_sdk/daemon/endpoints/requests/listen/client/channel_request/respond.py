"""An answer to a request."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.daemon.endpoints.requests.id import RequestId

__all__ = ["Respond"]


class Respond(Model):
    """The caller's answer to one request it was sent."""

    id: RequestId
    """Which request, by the id it came with."""
    response: list[ContentBlock]
    """The answer: its content, in order, as a chat message's is. The daemon
    reads none of it, and the creator is sent it as it is."""
