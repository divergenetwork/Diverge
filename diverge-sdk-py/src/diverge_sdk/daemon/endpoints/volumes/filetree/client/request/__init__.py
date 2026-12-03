"""Filetree request data. What a caller hands the daemon to see a
volume's tree: which one, and the subtree."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
