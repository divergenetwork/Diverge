"""Connect request data. What a caller hands the daemon to open a
connection into a compartment: which, and nothing else."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
