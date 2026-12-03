"""Performing a connect, rather than describing it.

`execute` opens the scope, reads that the connection is open, makes the
relayed connection's handshake as its connector, and hands back the
`Connected` daemon: a handle speaking the daemon protocol.

Its own files are flattened into it, so everything is named through
this module and not through the file it lives in."""

from diverge_sdk._lazy import submodules

from .connected import *  # noqa: F403
from .execute import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
