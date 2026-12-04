"""What the daemon answers on the provider's half of a connection."""

from __future__ import annotations

from typing import TypeAlias

from diverge_sdk.wire.frame import server

__all__ = ["Frame", "encode", "decode"]

Frame: TypeAlias = server.ServerFrame
"""One server frame of the relayed connection, the daemon's: what the
daemon answers the provider's half with, one per channel response, the
first its token. The provider relays it to the connector unread; after
the handshake it is sealed, so it is the frame's bytes that cross, and
`shared.daemons.server.Owned` is how they are held."""

encode = server.encode
"""The frame's bytes, as `wire.frame.server` writes them."""

decode = server.decode
"""The frame out of its bytes, as `wire.frame.server` reads them."""
