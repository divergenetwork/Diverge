"""Performing the exchange, rather than describing it.

`execute` runs a tool container and hands back its id, an
`ExecuteHandle` (the scope held for the container's life, every channel a
caller may open into it, the five MCP exchanges above all, and the end of
the run) and the `ExecuteStream`, the container's activity off the
scope's main stream, one `Event` at a time: the proxy's word that the
container went active, or inactive. The channels the provider opens back
are answered as they come, through the caller's
`provider.client.Answerers`.

Its own files are flattened into it, so everything is named through this
module and not through the file it lives in."""

from diverge_sdk._lazy import submodules

from .event import *  # noqa: F403
from .exec import *  # noqa: F403
from .filetree import *  # noqa: F403
from .read import *  # noqa: F403
from .transfer import *  # noqa: F403
from .write_path import *  # noqa: F403
from .execute_stream import *  # noqa: F403
from .execute_handle import *  # noqa: F403
from .execute import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
