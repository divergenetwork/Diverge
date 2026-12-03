"""A request wanted no more."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.daemon.endpoints.requests.id import RequestId

__all__ = ["Withdrawn"]


class Withdrawn(Model):
    """One request that is no longer to be answered: another listener
    answered it, or its creator took it back, or went. An id the listener
    was never sent is to be ignored."""

    id: RequestId
    """Which request."""
