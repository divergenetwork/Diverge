"""Container FUSE serve request data.

`Frame` names the container and the subtree to serve, and naming them is
the whole request."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
