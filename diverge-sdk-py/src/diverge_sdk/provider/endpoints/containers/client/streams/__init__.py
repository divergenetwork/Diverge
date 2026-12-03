"""The client-opened channels that stream."""

from diverge_sdk._lazy import submodules

from .channel_stream import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
