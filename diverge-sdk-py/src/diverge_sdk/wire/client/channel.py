"""One channel a caller opened inside a scope, and what comes back."""

from __future__ import annotations

from dataclasses import dataclass

from ..credit import Receiver

__all__ = ["Channel"]


@dataclass(frozen=True, slots=True)
class Channel:
    """A channel that has been opened inside a scope, and what comes back
    on it: what `Handle.send_channel_request` gives back. The number is
    this end's; the server counts its own channels separately.

    Where the scope's request gives this channel a cancel of its own,
    `response_receiver` closed before the channel's finish sends it, and
    the server ends the answer where it arrives. A channel with none is
    not stopped apart from its scope. See `wire.cancel`."""

    channel: int
    """The channel's number, chosen by this end; meaningful only inside
    the scope it was opened in."""
    response_receiver: Receiver[bytes]
    """The server's answer, frame by frame: whole frames, headers
    included. Ends at the finish frame; ending without one means the
    connection went first, or the scope did."""
