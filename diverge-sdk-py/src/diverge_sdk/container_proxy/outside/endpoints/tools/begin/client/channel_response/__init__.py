"""What the server sends back on a begin, one module per kind of channel
the proxy opens.

Every one answers the CONTAINER, relayed: `postgres` is what its
database said, `daemon` the server frames that answer a frame of its
daemon connection; each the shape `shared` defines."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        daemon as daemon,
        postgres as postgres,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("daemon", "postgres"))
