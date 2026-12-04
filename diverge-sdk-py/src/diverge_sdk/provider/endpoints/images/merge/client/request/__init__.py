"""Image merge request data: the sources, and what is taken from each."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403
from .part import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
