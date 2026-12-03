"""The edit response: edited, no such volume, no room, content too large,
the volume held, forbidden, or a failure."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
