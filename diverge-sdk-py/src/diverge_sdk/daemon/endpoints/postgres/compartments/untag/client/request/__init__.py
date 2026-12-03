"""Untag request data. What a caller hands the daemon to take tags off a
compartment: which, and the tags."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
