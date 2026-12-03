"""That a provider lists the identities announced on it."""

from __future__ import annotations

from diverge_sdk._model import Strict

__all__ = ["DiscoveryCapabilities"]


class DiscoveryCapabilities(Strict):
    """The provider serves `daemons.announce` and `daemons.list`: an
    identity connected to it may be announced there, and found. An
    object with no members: there is nothing to state but that it is
    done, and a provider on which none is announced or listed states no
    object at all. It governs the two together, and says nothing of
    `connections` or of `messages`."""
