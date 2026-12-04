"""What the daemon's half of a connection carries back to the provider."""

from __future__ import annotations

from typing import TypeAlias

from diverge_sdk.wire.frame import client

__all__ = ["Frame", "encode", "decode"]

Frame: TypeAlias = client.ClientFrame
"""One client frame of the relayed connection, the connector's: what the
provider answers the daemon's half with, one per channel response, the
first the connector's token. Relayed unread; after the handshake it is
sealed, and `shared.daemons.client.Owned` is how it is held."""

encode = client.encode
"""The frame's bytes, as `wire.frame.client` writes them."""

decode = client.decode
"""The frame out of its bytes, as `wire.frame.client` reads them."""
