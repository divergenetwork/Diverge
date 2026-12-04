"""The request, made."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.daemon.endpoints.requests.id import RequestId

__all__ = ["Created"]


class Created(Model):
    """The request exists: listeners are being sent it."""

    id: RequestId
    """What it is known by, drawn at random by the daemon: what each listener
    is sent it under."""
