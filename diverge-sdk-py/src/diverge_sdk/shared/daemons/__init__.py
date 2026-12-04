"""What a daemon connecting to another daemon through a provider is
made of, which neither end's wire owns.

A daemon is a client of a provider, and so is another daemon; the
provider is the one thing both are connected to, so it is where one
reaches the other. The accepting daemon holds a `daemons::accept`
scope on the provider; the connecting one opens a `daemons::connect`
scope naming the acceptor by the identity the provider knows it by.
The provider tells the acceptor of the connector as a `Connection`: an
id the provider minted for the pair of channels the connection rides,
and the connector's identity and address as the provider's own word.

From then on the messages of a daemon connection cross the provider
as bytes it does not read: the connector's one way, held as
`client.Owned`, the acceptor's the other, held as `server.Owned`. The
relayed connection begins with the handshake (three frames in the
clear, the connector's first); every message after them is a frame
sealed under keys only the two daemons hold.
"""

from typing import TYPE_CHECKING

from diverge_sdk._lazy import submodules

from .connection import *  # noqa: F403

if TYPE_CHECKING:
    from . import (
        client as client,
        server as server,
    )

if not TYPE_CHECKING:
    __getattr__, __dir__ = submodules(__name__, ('client', 'server', ))
