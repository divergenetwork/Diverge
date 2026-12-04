"""What a server's response frame carries for an image listing."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.shared.listing.change import Added as AddedChange
from diverge_sdk.shared.listing.change import Change
from diverge_sdk.shared.listing.change import Changed as ChangedChange
from diverge_sdk.shared.listing.change import Listed
from diverge_sdk.shared.listing.change import Removed as RemovedChange
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

from .... import _codec
from .image import Image, read_image, write_image

__all__ = [
    "Frame",
    "FRAME",
    "Added",
    "Changed",
    "Removed",
    "ErrorVariant",
    "encode",
    "decode",
    "change",
    "from_change",
]


class Added(Strict):
    """An image the caller owns, listed now and not before. Tag `0`."""

    added: Image


class Changed(Strict):
    """An image listed already, as it is now: a push added platforms to
    what is held of it, or a publish added a reference. Tag `1`."""

    changed: Image


class Removed(Strict):
    """An image listed already, owned no more: as it was last sent.
    Tag `2`."""

    removed: Image


class ErrorVariant(Strict):
    """A failure. See `shared.error.Error` for why it says so little.
    Tag `5`."""

    error: shared_error.Error


Frame = Added | Changed | Removed | Literal["listed"] | Literal["unsupported"] | ErrorVariant | Literal["already_open"]
"""An image added, changed or removed; the word that the listing is
whole; the news that the provider has no Store; a failure; or that a
listing is open already. First every image the caller owns, each
`added`; then exactly one `listed`; then, for the scope's life, every
change. The finish follows the caller's cancel, the caller gone, or
exactly one `unsupported`, `error` or `already_open`.

A payload leads with one byte saying which (`0` `added`, `1` `changed`,
`2` `removed`, `3` `listed`, `4` `unsupported`, `5` `error`, `6`
`already_open`) and the rest is the image's postcard, the error's JSON,
or nothing."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

ADDED = 0
CHANGED = 1
REMOVED = 2
LISTED = 3
UNSUPPORTED = 4
ERROR = 5
ALREADY_OPEN = 6


def encode(frame: Frame) -> bytes:
    """The tag, then the image's postcard, the error's JSON, or
    nothing."""
    if isinstance(frame, Added):
        return _codec.payload(ADDED, frame.added, write_image)
    if isinstance(frame, Changed):
        return _codec.payload(CHANGED, frame.changed, write_image)
    if isinstance(frame, Removed):
        return _codec.payload(REMOVED, frame.removed, write_image)
    if isinstance(frame, ErrorVariant):
        return _codec.error_payload(ERROR, frame.error)
    if frame == "listed":
        return tagged(LISTED)
    if frame == "unsupported":
        return tagged(UNSUPPORTED)
    return tagged(ALREADY_OPEN)


def decode(data: bytes) -> Frame:
    """A frame out of its payload; a tag that names no variant is
    `unexpected_tag`."""
    tag, rest = split_tag(data)
    if tag == ADDED:
        return Added(added=_codec.body(rest, read_image))
    if tag == CHANGED:
        return Changed(changed=_codec.body(rest, read_image))
    if tag == REMOVED:
        return Removed(removed=_codec.body(rest, read_image))
    if tag == LISTED:
        return "listed"
    if tag == UNSUPPORTED:
        return "unsupported"
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    if tag == ALREADY_OPEN:
        return "already_open"
    raise DecodeError("unexpected_tag", tag)


def change(frame: Frame) -> Change[Image] | None:
    """What this frame tells a listing (a `Change`) or `None` for the
    answers that end the scope, which tell it nothing."""
    if isinstance(frame, Added):
        return AddedChange(frame.added)
    if isinstance(frame, Changed):
        return ChangedChange(frame.changed)
    if isinstance(frame, Removed):
        return RemovedChange(frame.removed)
    if frame == "listed":
        return Listed()
    return None


def from_change(item: Change[Image]) -> Frame:
    """The frame a `Change` is: the Rust's `From<Change<Image>>`."""
    if isinstance(item, AddedChange):
        return Added(added=item.item)
    if isinstance(item, ChangedChange):
        return Changed(changed=item.item)
    if isinstance(item, RemovedChange):
        return Removed(removed=item.item)
    return "listed"
