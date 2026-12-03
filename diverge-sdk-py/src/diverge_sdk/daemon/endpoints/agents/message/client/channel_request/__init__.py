"""The channels a client opens on a message scope: the cancel of a
watch."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
