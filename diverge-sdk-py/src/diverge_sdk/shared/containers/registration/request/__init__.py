"""The ask: the dependencies and the declaration, verbatim."""

from diverge_sdk._lazy import submodules

from .request import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
