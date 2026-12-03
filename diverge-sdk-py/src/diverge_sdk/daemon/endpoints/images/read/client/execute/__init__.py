"""Performing the daemon's read scope, rather than describing it.

`execute` opens the scope of one image, reads whether the daemon can
supply it, and where it can hands back an `ExecuteHandle`: the
provider scope's own, since the channels are the same — one method per
ask, and the cancel.

Its own files are flattened into it, so everything is named through
this module and not through the file it lives in."""

from diverge_sdk._lazy import submodules

from .error import *  # noqa: F403
from .execute import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
