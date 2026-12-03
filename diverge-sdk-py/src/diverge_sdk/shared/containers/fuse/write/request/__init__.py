"""The ask: the mount, the file's path in it, the offset, and the bytes."""

from diverge_sdk._lazy import submodules

from .request import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
