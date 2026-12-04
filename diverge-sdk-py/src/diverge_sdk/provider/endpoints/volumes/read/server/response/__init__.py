"""What a provider sends on a volume read: the file's pieces, or why not."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
