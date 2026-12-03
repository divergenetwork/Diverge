"""A listen's frames: each message sent to the caller."""

from diverge_sdk._lazy import submodules

from .message import *  # noqa: F403
from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
