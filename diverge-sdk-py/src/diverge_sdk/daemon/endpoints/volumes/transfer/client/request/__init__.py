"""Transfer request data. What a caller hands the daemon to transfer:
which volume, the path in it, and where it lands."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
