"""One file, written into the container: the confirmation."""

from __future__ import annotations

from diverge_sdk.shared import error as shared_error

from .....client.answered.answered import Item, Refusal
from ...server.channel_response.write_path import frame as write_path_frame

__all__ = ["WritePath"]


def WritePath(payload: bytes) -> Item[None] | Refusal[shared_error.Error]:
    """The file is at the path, once; or the error that it is not."""
    answer = write_path_frame.decode(payload)
    if isinstance(answer, write_path_frame.ErrorVariant):
        return Refusal(answer.error)
    return Item(None)
