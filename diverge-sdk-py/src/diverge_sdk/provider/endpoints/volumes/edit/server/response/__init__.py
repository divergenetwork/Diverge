"""What a provider answers a volume edit."""

from diverge_sdk._lazy import submodules

from .edit import *  # noqa: F403
from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
