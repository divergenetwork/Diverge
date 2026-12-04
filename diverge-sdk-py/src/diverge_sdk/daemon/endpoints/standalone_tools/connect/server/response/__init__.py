"""The connect response: the tool connected, with what the daemon tells
of it, no such tool, forbidden, or a failure."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
