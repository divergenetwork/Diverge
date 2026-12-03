"""Stat request data. What a caller hands the daemon to stat a volume:
which one, and nothing else."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
