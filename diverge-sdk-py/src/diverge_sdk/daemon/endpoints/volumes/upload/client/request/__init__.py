"""Upload request data.

`Frame` says which volume, where, and for a directory which files. The
bytes themselves do not travel here: the daemon asks for them."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
