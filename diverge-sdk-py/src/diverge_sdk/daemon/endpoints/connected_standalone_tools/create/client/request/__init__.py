"""Create request data: the daemon, the route, the tool there, and the
name."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
