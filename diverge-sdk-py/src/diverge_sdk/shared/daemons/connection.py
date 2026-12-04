"""One daemon connection, as the provider tells the acceptor of it."""

from __future__ import annotations

import ipaddress
from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Model
from diverge_sdk.shared.identity import Identity

__all__ = ["Connection"]


class Connection(Model):
    """A connector arriving: what the provider says of it when it opens
    the acceptor's half of the connection. The id correlates the two
    channels the connection is, as a container program's daemon
    connection is correlated; the identity and the address are the
    provider's own word (the identity it authorized the connector's
    connection under, the peer address it saw that connection come
    from). Who the connector is to the acceptor is the relayed
    connection's own handshake's to say."""

    connection_id: Annotated[int, Field(ge=0, le=0xFFFF_FFFF)]
    """The connection, by the id the provider minted: what the acceptor
    quotes when it opens its own half."""
    identity: Identity
    """The identity the provider authorized the connector under."""
    address: ipaddress.IPv4Address | ipaddress.IPv6Address
    """Where the connector's connection to the provider came from, as
    the provider saw it."""
