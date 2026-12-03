"""The channels the proxy opens on the server.

Everything the container asks of the world outside (its database
connections, its daemon connection, its tool calls outward) and nothing
the proxy asks on its own account. See `Frame`."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
