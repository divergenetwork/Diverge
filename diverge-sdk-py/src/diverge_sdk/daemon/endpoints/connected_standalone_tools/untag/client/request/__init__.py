"""Untag request data.

What a caller hands the daemon to take tags off a connected tool: which
one and the tags, and nothing else. There is nothing to establish and
nothing to resume, which is why this is one type and not a module of
them."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
