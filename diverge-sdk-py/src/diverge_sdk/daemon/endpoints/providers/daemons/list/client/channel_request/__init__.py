"""The one channel a client opens on a providers daemons list scope: the
cancel."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
