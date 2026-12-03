"""The list response: the daemons, one value each, or a failure.

`Frame` is what a response frame holds — one `Daemon`, forbidden, or a
failure. `Daemon` is what one is."""

from diverge_sdk._lazy import submodules

from diverge_sdk.daemon.endpoints.daemons.daemon import Daemon as Daemon

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
