"""The remote daemons a grant lists."""

from __future__ import annotations

from diverge_sdk._model import Strict
from diverge_sdk.daemon.endpoints.daemons.id import DaemonId

__all__ = ["Listed"]


class Listed(Strict):
    """Exactly the remote daemons listed, as a grant's `within` names them:
    the object `{"ids":[...]}`, one member and no other, so that it
    decodes as neither the word `"any"` nor a tags test. Each is a
    remote daemon by the ID of the daemon's record of it. It reaches
    those and no other, whatever their tags; one that does not exist, or
    no longer does, is reached by nothing. An empty list reaches
    nothing."""

    ids: list[DaemonId]
    """The remote daemons reached."""
