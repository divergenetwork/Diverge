"""The channels the server opens on the proxy during a tree.

One, and it ends the scope that opened it: see `Frame`."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
