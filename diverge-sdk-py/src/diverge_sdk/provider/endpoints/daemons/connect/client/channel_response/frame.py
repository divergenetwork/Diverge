"""What the connector answers on the provider's channel."""

from __future__ import annotations

from typing import TypeAlias

from diverge_sdk.wire.frame import client

__all__ = ["Frame", "encode", "decode"]

Frame: TypeAlias = client.ClientFrame
"""One client frame of the relayed connection, the connector's: what it
answers the one channel the provider opens on the scope with, one per
channel response, the first its token. The provider relays it to the
acceptor unread; the connector finishes the channel to hang up."""

encode = client.encode
"""The frame's bytes, as `wire.frame.client` writes them."""

decode = client.decode
"""The frame out of its bytes, as `wire.frame.client` reads them."""
