"""Serving a volume: the FUSE asks, answered from it.

A caller names a volume and holds the scope; for as long as it does, it
opens channels on the scope carrying the nine asks of
`shared.containers.fuse` (a stat, a piece read, a piece written, a
truncate, a setattr, a listing, a removal, a rename, a mkdir) with no
mount id, since the scope is the volume, and the provider answers each
from the volume as a caller's own server would answer a mount. A caller
that holds no storage of its own bridges a mount on one provider to a
volume on another through this scope. A FUSE serve takes the SHARED
hold, the one a run takes, as far as the mode and the provider's
capabilities allow. Split by who SENDS: the asks and the cancel are in
`client`, the answers in `server`."""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ("client", "server"))
