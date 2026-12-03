"""What the scopes' executors share: the asks a proxy opens on a scope,
read as a stream.

`Asks` reads a scope's inbox (the channel requests the proxy opens on
it) and yields each with the proxy's channel number, so whoever answers
can quote it back; `Ask` is what a begin scope's asks decode to, owned,
so both families' frames become one thing to relay. The rest of what an
executor needs (the readers over a channel this end opened, the unary
exchange, the error types) is `provider.endpoints.containers.client`'s,
used as the caller's executors use it: the server is the client on
this wire.

Its own files are flattened into it, so everything is named through
this module and not through the file it lives in."""

from diverge_sdk._lazy import submodules

from .ask import *  # noqa: F403
from .asks import *  # noqa: F403

__getattr__, __dir__ = submodules(__name__, ())
