"""Create request data.

What a caller hands the daemon to make a template: the `Template`
itself, and nothing else — no name, since the template's id is its hash."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
