"""That a provider relays daemon connections."""

from __future__ import annotations

from diverge_sdk._model import Strict

__all__ = ["ConnectionsCapabilities"]


class ConnectionsCapabilities(Strict):
    """The provider serves `daemons.accept` and `daemons.connect`: it
    relays a daemon connection between two identities connected to it.
    An object with no members: there is nothing to state but that it is
    done, and a provider that relays none states no object at all. It
    governs the two together, and says nothing of `discovery` or of
    `messages`: a provider states any of the three without the others."""
