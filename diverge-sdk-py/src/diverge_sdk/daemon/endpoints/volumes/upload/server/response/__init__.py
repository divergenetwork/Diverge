"""The upload response: the files in place, no such volume, the volume
held, forbidden, or a failure."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
