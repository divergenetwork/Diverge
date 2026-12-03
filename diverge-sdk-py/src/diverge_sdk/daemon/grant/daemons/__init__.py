"""Grants over the remote daemons the daemon reaches.

What a role may allow over the remote daemons the daemon reaches, in the shapes `grant` states:
`Make` and `Over`, defined once in `shared.permission` and re-exported;
and `Permission`, one grant's worth, reaching every one, or as far as
the family's own list `Filter`, read as a test lets through."""

from diverge_sdk._lazy import submodules

from diverge_sdk.shared.permission.daemons.make import Make as Make
from diverge_sdk.shared.permission.daemons.over import Over as Over

from .permission import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
