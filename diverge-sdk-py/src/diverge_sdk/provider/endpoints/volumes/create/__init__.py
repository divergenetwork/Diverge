"""Making a volume.

A caller names one, says how big it is and what mode it is in; a
provider makes it and says so. It outlives the scope that made it: a
volume persists until a `delete` destroys it, across connections,
restarts and every container that ever mounted it. Split by who SENDS:
the ask is in `client`, the answer in `server`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("client", "server"))
