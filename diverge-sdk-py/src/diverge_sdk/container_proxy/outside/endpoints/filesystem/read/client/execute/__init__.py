"""Performing a read, rather than describing it.

`execute` opens the scope naming the file and hands back an
`ExecuteStream` of its bytes, piece by piece, to the finish, or the
proxy's error, last. A read ends by itself, so there is no handle.

Its own files are flattened into it, so everything is named through
this module and not through the file it lives in."""

from diverge_sdk._lazy import submodules

from .error import *  # noqa: F403
from .execute import *  # noqa: F403
from .execute_stream import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
