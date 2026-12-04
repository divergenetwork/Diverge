"""Ending the message from the caller's side."""

from __future__ import annotations

from diverge_sdk.provider.endpoints import _execute
from diverge_sdk.wire.client.handle import Handle

from .. import channel_request

__all__ = ["Cancel"]


class Cancel(_execute.Cancel):
    """The caller's word that it is done: sends the one channel request
    of the message, after which the provider finishes the scope and the
    `Sending` reads the finish. A connection already gone takes the cancel
    nowhere, and the stream has ended on its own."""

    __slots__ = ()

    def __init__(self, handle: Handle, scope: int) -> None:
        super().__init__(handle, scope, channel_request.encode("cancel"))
