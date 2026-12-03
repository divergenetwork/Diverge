"""The channels the server opens on the proxy.

The one every begin scope has (the server's half of a database
connection) and then this family's own. See `Frame`."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
