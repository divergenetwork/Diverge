"""What the daemon's half of a connection carries back to the provider:
the connector's client frames."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
