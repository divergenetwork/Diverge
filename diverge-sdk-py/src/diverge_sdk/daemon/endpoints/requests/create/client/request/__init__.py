"""Create request data: the request, and whom it is made of."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403
from .to import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
