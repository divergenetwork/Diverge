"""The content ask: the one channel the daemon opens on an upload, once
per file."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
