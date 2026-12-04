"""What a provider sends back for an image deletion, and what its manager
says a deletion did."""

from diverge_sdk._lazy import submodules

from .deletion import *  # noqa: F403
from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
