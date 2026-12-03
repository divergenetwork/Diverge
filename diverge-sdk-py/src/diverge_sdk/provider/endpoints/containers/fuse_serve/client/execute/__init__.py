"""Performing a container FUSE serve, rather than describing it.

`execute` opens the scope naming the container and the subtree, waits
for the provider to say it is serving, and hands back an
`ExecuteHandle`: one `ExecuteHandle.ask` at a time, each its own
channel and its own one answer, the `ExecuteHandle.filetree`, and
`ExecuteHandle.cancel` to end the scope.

Its own files are flattened into it, so everything is named through
this module and not through the file it lives in."""

from diverge_sdk._lazy import submodules

from .error import *  # noqa: F403
from .execute import *  # noqa: F403
from .execute_handle import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
