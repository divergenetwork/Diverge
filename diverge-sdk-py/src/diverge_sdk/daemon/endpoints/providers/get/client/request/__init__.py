"""Get request data. What a caller hands the daemon to get one provider:
its identity, and nothing else."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
