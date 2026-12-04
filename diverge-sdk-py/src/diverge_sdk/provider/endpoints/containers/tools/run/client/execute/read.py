"""One file, read out of the container."""

from __future__ import annotations

from typing import TypeAlias

from diverge_sdk.shared import error as shared_error

from .....client.answered.answered import Item, Refusal
from .....client.streams.channel_stream import ChannelStream
from ...server.channel_response.read import frame as read_frame

__all__ = ["Read", "ReadStream"]


def Read(payload: bytes) -> Item[bytes] | Refusal[shared_error.Error]:
    """The file's pieces in order until the finish; an error is the file
    not read, or not all of it."""
    answer = read_frame.decode(payload)
    if isinstance(answer, read_frame.Body):
        return Item(answer.body)
    return Refusal(answer.error)


ReadStream: TypeAlias = ChannelStream[bytes, shared_error.Error]
"""A file's bytes, in pieces."""
