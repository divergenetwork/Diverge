"""The channels a caller opens on the daemon's read scope: the three
asks, and the cancel. See `Frame`."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
