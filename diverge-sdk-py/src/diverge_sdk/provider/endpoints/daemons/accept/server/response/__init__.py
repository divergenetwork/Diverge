"""The accept's one response: the identity accepted under, an error, or a
refusal."""

from diverge_sdk._lazy import submodules

from .accepting import *  # noqa: F403
from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
