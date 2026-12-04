"""What a provider answers a volume stat: the stat, or why not."""

from diverge_sdk._lazy import submodules

from .stat import *  # noqa: F403
from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
