"""What the daemon opens on an accept: its half of a connection, and the
cancel."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
