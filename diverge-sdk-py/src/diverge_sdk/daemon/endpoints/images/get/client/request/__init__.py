"""Get request data. What a caller hands the daemon to get an image:
which provider's Store, which digest, and nothing else."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
