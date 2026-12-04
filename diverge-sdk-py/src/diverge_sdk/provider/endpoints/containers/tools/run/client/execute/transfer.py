"""One file, copied into another container: the confirmation."""

from __future__ import annotations

from diverge_sdk.shared import error as shared_error

from .....client.answered.answered import Item, Refusal
from ...server.channel_response.transfer import frame as transfer_frame

__all__ = ["Transfer"]


def Transfer(payload: bytes) -> Item[None] | Refusal[shared_error.Error]:
    """The file is at the destination in the other container, once; or
    the error that it is not."""
    answer = transfer_frame.decode(payload)
    if isinstance(answer, transfer_frame.ErrorVariant):
        return Refusal(answer.error)
    return Item(None)
