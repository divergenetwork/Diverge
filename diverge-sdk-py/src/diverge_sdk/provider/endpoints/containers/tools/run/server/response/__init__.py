"""What a provider sends back on a tool container run: the id, or a
failure. See `Frame`."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
