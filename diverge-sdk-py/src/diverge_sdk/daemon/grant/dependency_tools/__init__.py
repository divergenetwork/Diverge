"""Grants over dependency tools.

What a role may allow over dependency tools, in the shapes `grant` states:
`Over`, defined once in `shared.permission` and re-exported;
and `Permission`, one grant's worth, reaching every one, or as far as
the family's own list `Filter`, read as a test lets through."""

from diverge_sdk._lazy import submodules

from diverge_sdk.shared.permission.dependency_tools.over import Over as Over

from .permission import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
