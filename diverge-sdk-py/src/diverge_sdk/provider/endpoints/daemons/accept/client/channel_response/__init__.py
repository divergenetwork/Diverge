"""What the daemon answers on the provider's half of a connection: its
server frames."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
