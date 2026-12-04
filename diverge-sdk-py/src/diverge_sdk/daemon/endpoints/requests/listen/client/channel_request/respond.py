"""An answer to a request."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.daemon.endpoints.requests.id import RequestId
from diverge_sdk.shared.containers._content import ContentBlocks

__all__ = ["Respond"]


class Respond(Model):
    """The caller's answer to one request it was sent."""

    id: RequestId
    """Which request, by the id it came with."""
    response: ContentBlocks
    """The answer: its content, in order, as a chat message's is. The daemon
    reads none of it, and the creator is sent it as it is."""
