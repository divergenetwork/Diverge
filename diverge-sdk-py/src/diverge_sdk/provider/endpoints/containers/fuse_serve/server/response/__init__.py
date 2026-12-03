"""Container FUSE serve response data.

`Frame` is what comes back on channel `0`, once: the subtree is served,
or a failure."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
