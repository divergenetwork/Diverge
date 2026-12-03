"""The served subtree's tree, and its changes, sent back by the
provider."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
