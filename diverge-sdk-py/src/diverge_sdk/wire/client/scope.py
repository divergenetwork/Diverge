"""One scope a caller opened, and the frames that arrive in it."""

from __future__ import annotations

from dataclasses import dataclass

from ..credit import Receiver

__all__ = ["Scope"]


@dataclass(frozen=True, slots=True)
class Scope:
    """A scope that has been opened, and the frames that will arrive in
    it: what `Handle.send_request` gives back. The scope is open from the
    moment this exists: the request has gone out, and the router already
    knows where to put what comes back.

    Two streams, because a channel number belongs to whoever opened it:
    `response_receiver` is the answer to the request, ending at the one
    finish of the scope; `request_receiver` is the server asking for
    something inside this scope, channel requests whose number is the
    SERVER's.

    Each receiver holds one frame ahead of its reader and no more (see
    `wire.credit`). Letting go of them (see `wire.cancel`):

    1. `response_receiver` closed before the scope's finish sends the
       request's cancel, where the request has one; the server ends the
       scope where the cancel arrives.
    2. Where the request has no cancel (it answers once) nothing is
       sent: the answer, if it still comes, is dropped where it lands.
    3. `request_receiver` closed sends nothing. What the server asks in
       the scope from then on is dropped where it lands, and stays
       unanswered until the scope ends.
    """

    scope: int
    """The scope's number, chosen by this end: in the header of every
    frame belonging to this scope, in both directions."""
    response_receiver: Receiver[bytes]
    """The answer to the request, frame by frame: whole frames, headers
    included. Ends at the finish frame; ending without one means the
    connection went first."""
    request_receiver: Receiver[bytes]
    """The requests the server makes inside this scope: whole frames,
    the channel number in each header the SERVER's, which is what an
    answer has to quote."""
