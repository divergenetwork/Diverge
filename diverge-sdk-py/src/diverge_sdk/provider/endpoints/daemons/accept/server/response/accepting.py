"""The identity an accept takes connections under."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.shared.identity import Identity

__all__ = ["Accepting"]


class Accepting(Model):
    """The accept open: the identity the daemon's connection to the
    provider is authorized under, which is what a connector names it by
    on a `daemons.connect`, and what it names this provider by to
    them."""

    identity: Identity
    """The daemon's identity, as the provider authorized it."""
