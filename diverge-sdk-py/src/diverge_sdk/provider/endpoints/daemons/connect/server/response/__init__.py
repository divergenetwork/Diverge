"""A connect's responses: the connection open, the acceptor's frames, an
error, or a refusal."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
