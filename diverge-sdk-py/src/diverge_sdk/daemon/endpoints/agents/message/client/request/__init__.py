"""Message request data: the agent, what is asked (a `Message` of one of
two kinds), and whether to watch."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403
from .message import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
