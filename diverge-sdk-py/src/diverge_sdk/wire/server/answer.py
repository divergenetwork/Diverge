"""One frame off a channel this end opened, read for what it is."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, TypeAlias

from ..frame import client as client_frame
from ..frame.error import FrameError

__all__ = ["Answer", "Frame", "answer"]


@dataclass(frozen=True, slots=True)
class Frame:
    """A response's payload."""

    payload: bytes


Answer: TypeAlias = Frame | Literal["finish"]
"""What one frame on a server-opened channel means: a response's
payload, or the finish, the channel over."""


def answer(data: bytes) -> Answer | None:
    """Read a frame the session routed onto a server-opened channel.
    `None` for a frame that is not a channel response at all: the session
    routes by header, so nothing else should arrive, and one that does
    is dropped rather than read as something it is not."""
    try:
        frame = client_frame.decode(data)
    except FrameError:
        return None
    if isinstance(frame, client_frame.ChannelResponse):
        return Frame(frame.payload)
    if isinstance(frame, client_frame.ChannelResponseFinish):
        return "finish"
    return None
