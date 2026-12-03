"""Upload request data: the dependency tool, the destination, and a directory's files."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
