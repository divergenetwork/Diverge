"""What a provider sends back for an image merge."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403
from .merged import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
