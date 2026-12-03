"""What answers it: a notification per frame, or the error that ends
the stream."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403
from .notification import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
