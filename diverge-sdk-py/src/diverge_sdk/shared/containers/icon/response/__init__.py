"""The answer: the icon's bytes, that there is none, why not, or that it
is too large."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
