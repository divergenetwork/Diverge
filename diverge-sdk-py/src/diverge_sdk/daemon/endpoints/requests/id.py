"""A request's name."""

from __future__ import annotations

from diverge_sdk._model import Model

__all__ = ["RequestId"]


class RequestId(Model):
    """What a request is known by, from its creation to its end: a string the
    daemon draws at random when the request is created, and which nothing
    else is read from. A listener answers a request by it, and is told of
    a withdrawal by it."""
