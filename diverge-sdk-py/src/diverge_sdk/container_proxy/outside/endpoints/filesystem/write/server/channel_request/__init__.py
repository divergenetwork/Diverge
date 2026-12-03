"""The one channel the proxy opens on the server during a write: for the
content. See `Frame`."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
