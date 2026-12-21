"""Where a request is served."""

from __future__ import annotations

from diverge_sdk.daemon.endpoints.daemons.id import DaemonId

__all__ = ["Relay"]

Relay = list[DaemonId]
"""Where a request is served: through other daemons, by the IDs of this
daemon's records of them, and of each next daemon's records in turn.
Every request carries this as an optional member, `relay`, an array of
IDs; absent or empty, the request is served by the daemon it was sent
to. A daemon that reads a request with `relay` takes the first ID off,
judges that the caller may relay to that record (the daemons grant's
`relay` reaching it, and nothing else), and puts the request on a
connection to the remote, one of those it keeps to the record, as the
account the record names, with the rest as its `relay` and the client
it read the request from added to its `via` (see `Via`), carrying
every frame both ways until the remote finishes. The requests a daemon
reads off one connection for one remote are put there in the order it
read them, and read there in that order. The remote's scope ends with
the request: when the remote finishes it, when the client cancels it,
and when the client is gone; the connection goes on carrying whatever
else is on it. A relay the
daemon will not make is answered as the request's own `forbidden` or
`error`."""
