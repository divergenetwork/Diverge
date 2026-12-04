"""A listener the request was sent to."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.daemon.creator.creator import Creator

__all__ = ["Delivered"]


class Delivered(Model):
    """One listener was sent the request, just now: one that was listening
    when the request was created, or one that came to listen after. Sent
    once for each listener, and never again for it: a listener that is
    sent the request again, on a later listen, is not named again."""

    to: Creator
    """Who was sent it: an account, by its identity, or an agent or a tool,
    as the daemon names a party — see `Creator`."""
