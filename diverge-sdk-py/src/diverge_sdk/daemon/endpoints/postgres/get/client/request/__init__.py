"""Get request data. What a caller hands the daemon to read the
database's mode: nothing, since there is exactly one."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
