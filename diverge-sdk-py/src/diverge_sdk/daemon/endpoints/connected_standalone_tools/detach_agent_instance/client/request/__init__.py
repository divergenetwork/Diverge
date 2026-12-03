"""Detach request data.

What a caller hands the daemon to detach a connected tool from one
agent: the two references, and nothing else."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
