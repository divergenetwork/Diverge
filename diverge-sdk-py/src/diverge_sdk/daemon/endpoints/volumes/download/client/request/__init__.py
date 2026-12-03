"""Download request data. What a caller hands the daemon to download:
which volume, and the path in it."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
