"""When an agent's lease ends."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.civilization._time import UtcDateTime

__all__ = ["Lease"]


class Lease(Model):
    """An agent's lease, as a create or a renew answers it: when it ends.
    `{"expires":...}`."""

    expires: UtcDateTime
    """When the lease ends, unless it is renewed first. On the wire an
    RFC 3339 timestamp in UTC."""
