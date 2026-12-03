"""That a provider exposes: it serves a frontend or an API to the
public."""

from __future__ import annotations

from diverge_sdk._model import Strict

__all__ = ["ExposeCapabilities"]


class ExposeCapabilities(Strict):
    """The provider exposes: `expose.url` answers the connected
    identity's base URL, and `expose.run` serves, beneath it, the
    requests the connector answers itself. An object with no members:
    there is nothing to state but that it is done, and a provider that
    exposes nothing states no object at all."""
