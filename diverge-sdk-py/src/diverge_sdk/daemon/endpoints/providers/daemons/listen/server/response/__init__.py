"""The listen response: the messages, one each, or a failure.

`Frame` is what a response frame holds; `Message` is what one message
is."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403
from .message import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
