"""The ask: the mount, the attributes to set, and the entry's path in it."""

from diverge_sdk._lazy import submodules

from .request import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
