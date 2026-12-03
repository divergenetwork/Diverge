"""Grants over the daemons connected through providers.

What a role may allow over the daemons connected through providers, in the shapes `grant` states:
`Over`, defined once in `shared.permission` and re-exported;
and `Permission`, one grant's worth, reaching every one, or as far as
a `providers.Reach`: the providers named by identity, those whose records carry some tags, or both lets through."""

from diverge_sdk._lazy import submodules

from diverge_sdk.shared.permission.providers_daemons.over import Over as Over

from .permission import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
