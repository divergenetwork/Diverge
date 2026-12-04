"""One ask a mount makes, owned."""

from __future__ import annotations

from typing import TypeAlias

from ...server.channel_request import frame as channel_request

__all__ = ["Ask", "from_frame"]

Ask: TypeAlias = channel_request.Frame
"""What a mount asks the server for, owned, so it outlives the message
it arrived in and is answered whenever the caller answers. No mount id:
the scope the ask arrived on is the mount, and the server puts the
caller's id back when it relays.

The Rust's owned form has a variant per ask with the ask's members; a
Python value owns its bytes already, so the owned form is the mount's
own frame, a `WriteVariant`'s bytes its own."""


def from_frame(frame: channel_request.Frame) -> Ask:
    """The frame, owned: what a mount's ask becomes once it is read."""
    return frame
