"""The get response: the mode, forbidden, or a failure. The mode comes
back as `Mode`, the very shape the daemon's configuration gives it in,
defined beside the family and not repeated here — but for a remote
mode's password, which is never answered."""

from diverge_sdk._lazy import submodules

from .frame import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
