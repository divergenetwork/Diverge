"""An accept scope, held."""

from __future__ import annotations

from typing import Literal

from diverge_sdk.shared.identity import Identity
from diverge_sdk.wire.client.handle import Handle
from diverge_sdk.wire.credit import Receiver
from diverge_sdk.wire.frame import server as server_frame
from diverge_sdk.wire.frame.error import FrameError

from .. import channel_request

__all__ = ["Accepting", "End"]

End = Literal["finished", "closed"]
"""How an accept ended: `finished`, the provider sent the scope's finish
(after the cancel, or with an error of its own); `closed`, the
connection went first, or a frame on the scope would not read."""


class Accepting:
    """An accept the provider has opened: the identity the daemon accepts
    under, and the scope, held. Every connection announced on it is
    answered on its own, by the `Acceptor` `execute` was handed; this is
    how the scope is ended and how its end is waited for. Letting go of
    it does not end the scope: `cancel` does."""

    __slots__ = ("identity", "_handle", "_scope", "_responses")

    identity: Identity
    """The identity the daemon's connection is authorized under: what
    connectors name it by."""

    def __init__(self, identity: Identity, handle: Handle, scope: int, responses: Receiver[bytes]) -> None:
        self.identity = identity
        self._handle = handle
        self._scope = scope
        self._responses = responses

    @property
    def scope(self) -> int:
        """The accept's scope number."""
        return self._scope

    async def cancel(self) -> None:
        """End the accept: one channel request, the cancel, after which
        the provider finishes the scope and every connection relayed on
        it ends. A connection gone is the `SendError` it is."""
        channel = await self._handle.send_channel_request(self._scope, channel_request.encode("cancel"))
        # The cancel's own channel is answered by its bare finish, read by
        # nobody.
        channel.response_receiver.close()

    async def wait(self) -> End:
        """Wait for the scope to end, reading past anything else on it:
        `finished` at the provider's finish, `closed` when the connection
        went first."""
        while True:
            data = await self._responses.recv()
            if data is None:
                return "closed"
            try:
                frame = server_frame.decode(data)
            except FrameError:
                return "closed"
            if isinstance(frame, server_frame.ResponseFinish):
                return "finished"
