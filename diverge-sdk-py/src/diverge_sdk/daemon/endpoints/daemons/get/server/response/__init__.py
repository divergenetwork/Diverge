"""The get response: the daemon, no such daemon, forbidden, or a failure.
The daemon comes back as `Daemon`, the very shape a list reports it
in, defined beside the list and not repeated here."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
