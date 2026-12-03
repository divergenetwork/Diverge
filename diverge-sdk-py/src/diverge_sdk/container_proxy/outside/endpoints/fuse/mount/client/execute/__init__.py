"""Performing a mount, rather than describing it.

`execute` opens the scope naming the path and the kind, waits for the
proxy to say the mount is made, and hands back an `ExecuteHandle`,
through which the server answers the mount's asks by the proxy's
channel numbers, and the `outside.client.Asks` the mount makes on its
scope, each an `Ask` with no mount id: the scope is the mount, and the
server knows which.

Its own files are flattened into it, so everything is named through
this module and not through the file it lives in."""

from diverge_sdk._lazy import submodules

from .ask import *  # noqa: F403
from .error import *  # noqa: F403
from .execute import *  # noqa: F403
from .execute_handle import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
