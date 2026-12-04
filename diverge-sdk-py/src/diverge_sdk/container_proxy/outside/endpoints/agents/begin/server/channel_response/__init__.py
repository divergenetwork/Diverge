"""The answers the proxy sends on the channels the server opened.

`daemon` is what the program sent on a daemon connection, `postgres` is
what the container's driver wrote on a database connection. `enqueue`
is the fate of what the server sent the agent: the family's own, the
shape `shared.containers` defines. What the agent says is not here: it
rides the begin's own main stream, `response`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        daemon as daemon,
        enqueue as enqueue,
        postgres as postgres,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("daemon", "enqueue", "postgres"))
