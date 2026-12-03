"""Volume FUSE serve request data. What a caller hands the daemon to have
a volume served: the volume, the mode it is meant to be in, and the
size of the layer an ephemeral one is served on."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
