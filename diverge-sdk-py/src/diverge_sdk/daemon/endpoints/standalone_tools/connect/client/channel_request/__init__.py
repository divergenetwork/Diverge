"""The channels a client opens on a connect scope: the disconnect, the
five MCP exchanges, and the cancel of a stream of notifications."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
