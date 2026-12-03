"""The answer: what the program declares."""

from diverge_sdk._lazy import submodules

from .response import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
