"""One volume, as a grant lists it."""

from __future__ import annotations

from diverge_sdk._model import Strict
from diverge_sdk.shared.identity import Identity

__all__ = ["Key"]


class Key(Strict):
    """One volume a grant reaches: the provider that holds it, by its
    identity, and the name that provider lists it under. The pair is the
    whole of how a volume is named. No other member validates."""

    provider: Identity
    """The provider, by its identity."""
    name: str
    """The name the provider lists the volume under; compared and not
    read."""
