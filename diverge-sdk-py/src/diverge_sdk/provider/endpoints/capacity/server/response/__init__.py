"""What a provider sends back for a capacity request: one frame, once."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
