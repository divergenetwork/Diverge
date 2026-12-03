"""What the proxy sends back on a mount: that it is made, or why not. See
`Frame`."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
