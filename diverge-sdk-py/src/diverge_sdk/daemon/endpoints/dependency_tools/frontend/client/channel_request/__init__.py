"""What a client may open on a frontend request: the body, its end, the cancel."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
