"""What a client's channel request frame carries on a providers daemons
list scope."""

from __future__ import annotations

from typing import Literal

from diverge_sdk.wire import cancel
from diverge_sdk.wire.decode import DecodeError, split_tag

__all__ = ["Frame", "CANCELS", "encode", "decode"]

Frame = Literal["cancel"]
"""What a client asks the daemon for while a providers daemons list is
open.

A payload leads with one byte saying which, and the rest is that
variant's own bytes.

| tag | asks for |
|-----|----------|
| `0` | `Cancel` |

One, and it answers nothing: what it does is said by the scope itself,
which finishes.

`cancel`, tag `0`: Stop listing. Tag `0`.

Carries nothing — the variant is bare; the daemon knows which list,
since the channel is on its scope — and it is the scope's cancel, as
`cancel` states one: it needs no room, the daemon acts on it where it
arrives, and this channel is answered with a bare finish. What follows
is the scope's finish: the daemon stops listing and finishes the
scope, and frames it had already sent precede the finish, since a
cancel is a request and not a recall. This is how a providers daemons
list, which never ends on its own, is ended. A cancel of a providers
daemons list that has already finished, or is finishing, changes
nothing; a second cancel changes nothing either."""

CANCEL = 0
"""Tag for `cancel`."""

CANCELS = cancel.scope(CANCEL)
"""What the request says of cancels: `cancel` ends its scope, and none
of its channels is cancelled apart from it."""


def encode(frame: Frame) -> bytes:
    """One byte, laid out by hand: one tag is not a shape a format would
    help with."""
    del frame
    return bytes((CANCEL,))


def decode(data: bytes) -> Frame:
    """The frame out of its payload: the tag alone, anything after it
    ignored rather than refused."""
    tag, _ = split_tag(data)
    if tag != CANCEL:
        raise DecodeError("unexpected_tag", tag)
    return "cancel"
