"""What a server's response frame carries for a volume listing."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.shared.listing.change import Added, Change, Changed, Listed, Removed
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

from ..... import _postcard
from .volume import Volume, read_volume, write_volume

__all__ = [
    "Frame",
    "FRAME",
    "AddedVariant",
    "ChangedVariant",
    "RemovedVariant",
    "ErrorVariant",
    "encode",
    "decode",
    "change",
    "from_change",
]


class AddedVariant(Strict):
    """A volume the caller has, listed now and not before. Tag `0`."""

    added: Volume


class ChangedVariant(Strict):
    """A volume listed already, whose `bytes` or `mode` changed: an edit.
    Tag `1`."""

    changed: Volume


class RemovedVariant(Strict):
    """A volume listed already, gone: deleted. Tag `2`."""

    removed: Volume


class ErrorVariant(Strict):
    """A failure. Tag `5`. The scope finishes after it."""

    error: shared_error.Error


Frame = (
    AddedVariant
    | ChangedVariant
    | RemovedVariant
    | Literal["listed"]
    | Literal["unsupported"]
    | ErrorVariant
    | Literal["already_open"]
)
"""One frame of a volume listing.

The volumes the caller has, each `added`; then `listed`, the word that
the listing as it stood is whole; then, for as long as the scope is
open, a frame per change (`added` for a volume created, `changed` for
one whose `bytes` or `mode` an edit changed, `removed` for one deleted)
until the caller's cancel. `unsupported` (the provider keeps no
volumes), an `error` and `already_open` (this connection has a volume
listing open already) end the scope, with nothing else sent.

On the wire one tag byte (`0` added, `1` changed, `2` removed, `3`
listed, `4` unsupported, `5` error, `6` already open), then the
variant's own bytes: a volume as postcard, the error as JSON, nothing
for the rest."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

ADDED = 0
CHANGED = 1
REMOVED = 2
LISTED = 3
UNSUPPORTED = 4
ERROR = 5
ALREADY_OPEN = 6


def _volume(tag: int, volume: Volume) -> bytes:
    writer = _postcard.Writer().u8(tag)
    write_volume(writer, volume)
    return writer.finish()


def encode(frame: Frame) -> bytes:
    """The tag, then the variant's own bytes."""
    if isinstance(frame, AddedVariant):
        return _volume(ADDED, frame.added)
    if isinstance(frame, ChangedVariant):
        return _volume(CHANGED, frame.changed)
    if isinstance(frame, RemovedVariant):
        return _volume(REMOVED, frame.removed)
    if isinstance(frame, ErrorVariant):
        return tagged(ERROR, shared_error.encode(frame.error))
    if frame == "listed":
        return tagged(LISTED)
    if frame == "unsupported":
        return tagged(UNSUPPORTED)
    return tagged(ALREADY_OPEN)


def decode(data: bytes) -> Frame:
    """A frame out of its payload: the tag, then the variant's own
    bytes."""
    tag, rest = split_tag(data)
    if tag == ADDED:
        return AddedVariant(added=_postcard.decode(rest, read_volume))
    if tag == CHANGED:
        return ChangedVariant(changed=_postcard.decode(rest, read_volume))
    if tag == REMOVED:
        return RemovedVariant(removed=_postcard.decode(rest, read_volume))
    if tag == LISTED:
        return "listed"
    if tag == UNSUPPORTED:
        return "unsupported"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    if tag == ALREADY_OPEN:
        return "already_open"
    raise DecodeError("unexpected_tag", tag)


def change(frame: Frame) -> Change[Volume] | None:
    """What this frame tells a listing (a `Change`, for `Listing.push`),
    or `None` for the answers that end the scope: unsupported, a
    failure, already open."""
    if isinstance(frame, AddedVariant):
        return Added(frame.added)
    if isinstance(frame, ChangedVariant):
        return Changed(frame.changed)
    if isinstance(frame, RemovedVariant):
        return Removed(frame.removed)
    if frame == "listed":
        return Listed()
    return None


def from_change(told: Added[Volume] | Changed[Volume] | Removed[Volume] | Listed) -> Frame:
    """Every change has a frame: what a server sends for what its
    listing tells."""
    if isinstance(told, Added):
        return AddedVariant(added=told.item)
    if isinstance(told, Changed):
        return ChangedVariant(changed=told.item)
    if isinstance(told, Removed):
        return RemovedVariant(removed=told.item)
    return "listed"
