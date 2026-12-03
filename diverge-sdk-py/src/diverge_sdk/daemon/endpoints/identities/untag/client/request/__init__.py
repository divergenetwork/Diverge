"""Untag request data.

What a caller hands the daemon to take tags off an identity: its issuer, its subject and
the tags, and nothing else."""


from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
