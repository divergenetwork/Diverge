"""What a server's response frame carries for a providers daemons list."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.shared.listing.change import Added, Change, Changed, Removed
from diverge_sdk.shared.listing.change import Listed as ListedChange
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

from .listed import Listed

__all__ = ["Frame", "FRAME", "AddedVariant", "ChangedVariant", "RemovedVariant", "ErrorVariant", "encode", "decode", "change", "from_change"]


class AddedVariant(Strict):
    """One identity, with its providers, listed now and not before. Tag `0`."""

    added: Listed


class ChangedVariant(Strict):
    """One identity listed already, its providers as they are now, differing
    from what was last sent. Tag `1`."""

    changed: Listed


class RemovedVariant(Strict):
    """One identity listed already, announced on no connected provider any
    more: as it was last sent. Tag `2`."""

    removed: Listed


class ErrorVariant(Strict):
    """A failure. Tag `5`.

    See `shared.error.Error` for why it says so little."""

    error: shared_error.Error


Frame = AddedVariant | ChangedVariant | RemovedVariant | Literal["listed"] | Literal["forbidden"] | ErrorVariant
"""A providers daemons list's answer: an identity added, changed or
removed, the word that the listing is whole, forbidden, or a failure.

A providers daemons list is a stream kept open. First every identity
announced on a connected provider when the scope opened, in order —
every connected provider's own listing read whole before it — the
first `count` of them, each as `Added`; then exactly one `Listed`;
then, for the scope's life, an identity come to be announced as
`Added`, one whose providers or announcements grew or shrank as
`Changed`, one announced on no connected provider any more as
`Removed` — the listing kept as the first `count`, so one leaving that
window is removed and one entering it added. The finish follows the
client's cancel, the client's connection ending, or exactly one
`Error`; or the scope is exactly one `Forbidden`, then the finish. A
payload leads with one byte saying which — `0` for `Added`, `1` for
`Changed`, `2` for `Removed`, `3` for `Listed`, `4` for `Forbidden`,
`5` for `Error` — and the rest is that variant's own JSON: one
`Listed` for the first three, the error for the last, nothing for the
others.

# A finish with nothing is an answer

The client cancelled before anything was sent, or the request was not
served: a scope that finishes with no response before it is that, not
a failure; a listing with nothing in it is `Listed` at once, and
watched. An `Error` is a failure: the daemon could not list, for
whatever reason it knows. What was sent before the failure precedes
the error; nothing follows it.

# Forbidden

`Forbidden` is an answer every endpoint has: the account the request
is served for — the connection's — or the tool the request came from
holds no grant allowing what the request asks over what it names, and
nothing changed. Where the answer is a stream it comes as an error
does: exactly one, with nothing before it, then the finish. Nothing is
retried. See `grant`.

# As JSON

For a client that prints what the daemon answered: the variant, snake
case, over its payload — `{"found":…}`, `{"error":…}` — and a bare
variant the string alone — `"not_found"`. The wire is the tag byte and
the payload, never this."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

ADDED = 0
CHANGED = 1
REMOVED = 2
LISTED = 3
FORBIDDEN = 4
ERROR = 5


def encode(frame: Frame) -> bytes:
    """A tag, then the variant's own JSON, if it has any."""
    if isinstance(frame, AddedVariant):
        return tagged(ADDED, json(frame.added))
    if isinstance(frame, ChangedVariant):
        return tagged(CHANGED, json(frame.changed))
    if isinstance(frame, RemovedVariant):
        return tagged(REMOVED, json(frame.removed))
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    if frame == "listed":
        return tagged(LISTED)
    return tagged(FORBIDDEN)


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own JSON,
    parsed as what the tag promised."""
    tag, rest = split_tag(data)
    if tag == ADDED:
        return AddedVariant(added=parse(Listed, rest))
    if tag == CHANGED:
        return ChangedVariant(changed=parse(Listed, rest))
    if tag == REMOVED:
        return RemovedVariant(removed=parse(Listed, rest))
    if tag == LISTED:
        return "listed"
    if tag == FORBIDDEN:
        return "forbidden"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    raise DecodeError("unexpected_tag", tag)


def change(frame: Frame) -> Change[Listed] | None:
    """What this frame tells a listing (a `Change`, for `Listing.push`),
    or `None` where it tells a listing nothing: forbidden, or a
    failure, the answers that end the scope."""
    if isinstance(frame, AddedVariant):
        return Added(frame.added)
    if isinstance(frame, ChangedVariant):
        return Changed(frame.changed)
    if isinstance(frame, RemovedVariant):
        return Removed(frame.removed)
    if frame == "listed":
        return ListedChange()
    return None


def from_change(told: Added[Listed] | Changed[Listed] | Removed[Listed] | ListedChange) -> Frame:
    """Every change has a frame: what a server sends for what its
    listing tells."""
    if isinstance(told, Added):
        return AddedVariant(added=told.item)
    if isinstance(told, Changed):
        return ChangedVariant(changed=told.item)
    if isinstance(told, Removed):
        return RemovedVariant(removed=told.item)
    return "listed"
