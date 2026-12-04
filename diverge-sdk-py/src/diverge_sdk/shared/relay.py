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
`relay` reaching it, and nothing else), connects to the remote as the
account the record names, and puts the request there with the rest as
its `relay`, carrying every frame both ways until the remote finishes.
A relay the daemon will not make is answered as the request's own
`forbidden` or `error`."""
