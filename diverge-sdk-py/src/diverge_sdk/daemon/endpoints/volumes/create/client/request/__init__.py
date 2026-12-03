"""Create request data. What a caller hands the daemon to create a
volume: the provider, and the three things a volume is made with."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
