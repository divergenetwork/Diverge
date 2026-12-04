"""What a provider sends back for an image stat: the stat, the news that
there is no Store, or a failure."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403
from .stat import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
