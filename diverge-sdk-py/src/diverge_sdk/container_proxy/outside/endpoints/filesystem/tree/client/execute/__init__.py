"""Performing a tree, rather than describing it.

`execute` opens the scope naming what to leave out and hands back an
`ExecuteStream` of the tree (a snapshot, then every change, for as long
as the scope lives) and an `ExecuteHandle` whose one method sends the
channel request that cancels it.

Its own files are flattened into it, so everything is named through
this module and not through the file it lives in."""

from diverge_sdk._lazy import submodules

from .error import *  # noqa: F403
from .execute import *  # noqa: F403
from .execute_handle import *  # noqa: F403
from .execute_stream import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
