"""Postgres list request data. What a caller hands the daemon to list the
connections: nothing, since there is exactly one database."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
