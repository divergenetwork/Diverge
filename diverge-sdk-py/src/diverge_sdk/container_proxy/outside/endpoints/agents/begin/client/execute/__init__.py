"""Performing a begin on an agent container, rather than describing it.

`execute` opens the scope, waits for `Begun`, and hands back four
things: an `ExecuteHandle`, through which the server opens the family's
own channels and answers the proxy's; the `outside.client.Asks` the
proxy opens on the scope, to relay; the `Chunks`, the agent's
conversation off the main stream; and what the program declared, a
`Registered`.

Its own files are flattened into it, so everything is named through
this module and not through the file it lives in."""

from diverge_sdk._lazy import submodules

from .chunks import *  # noqa: F403
from .error import *  # noqa: F403
from .execute import *  # noqa: F403
from .execute_handle import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
