"""What a provider answers a volume create."""

from diverge_sdk._lazy import submodules

from .creation import *  # noqa: F403
from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
