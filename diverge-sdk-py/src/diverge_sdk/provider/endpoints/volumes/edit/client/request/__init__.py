"""The volume edit request: the volume, and the change."""

from diverge_sdk._lazy import submodules

from .change import *  # noqa: F403
from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
