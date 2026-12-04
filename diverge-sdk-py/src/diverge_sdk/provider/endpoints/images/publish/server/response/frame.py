"""What a server's response frame carries for an image publish."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

from .... import _codec
from .blob import Blob, read_blob, write_blob
from .published import Published, read_published, write_published

__all__ = ["Frame", "FRAME", "BlobVariant", "PublishedVariant", "ErrorVariant", "encode", "decode"]


class BlobVariant(Strict):
    """A blob the registry took from the provider. Tag `0`."""

    blob: Blob


class PublishedVariant(Strict):
    """The registry holds the image, with every tag asked for. Tag `1`."""

    published: Published


class ErrorVariant(Strict):
    """A failure. Tag `9`."""

    error: shared_error.Error


Frame = (
    BlobVariant
    | PublishedVariant
    | Literal["not_found"]
    | Literal["incomplete"]
    | Literal["registry_unlisted"]
    | Literal["malformed"]
    | Literal["unauthorized"]
    | Literal["denied"]
    | Literal["unsupported"]
    | ErrorVariant
)
"""A blob uploaded; the image published; a refusal; or the news that the
provider could not. Zero or more `blob` frames, then exactly one of the
rest, then the finish. A payload leads with one byte saying which (`0`
`blob`, `1` `published`, `2` `not_found`, `3` `incomplete`, `4`
`registry_unlisted`, `5` `malformed`, `6` `unauthorized`, `7` `denied`,
`8` `unsupported`, `9` `error`) and the rest is the postcard, the
error's JSON, or nothing. `not_found`: the caller owns no image by the
digest; `incomplete`: it does not hold every platform its manifest
names; `registry_unlisted`: the registry is none of the provider's;
`malformed`: the repository path or a tag is not one; `unauthorized`:
the registry did not take the credential, or wanted one; `denied`: it
took it, and it may not write there; `unsupported`: no Store. A publish
that ends with any but `published` may have left blobs in the registry;
no tag was moved unless the answer is `published`."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

BLOB = 0
PUBLISHED = 1
NOT_FOUND = 2
INCOMPLETE = 3
REGISTRY_UNLISTED = 4
MALFORMED = 5
UNAUTHORIZED = 6
DENIED = 7
UNSUPPORTED = 8
ERROR = 9

_BARE: dict[str, int] = {
    "not_found": NOT_FOUND,
    "incomplete": INCOMPLETE,
    "registry_unlisted": REGISTRY_UNLISTED,
    "malformed": MALFORMED,
    "unauthorized": UNAUTHORIZED,
    "denied": DENIED,
    "unsupported": UNSUPPORTED,
}

_BY_TAG: dict[int, Literal[
    "not_found", "incomplete", "registry_unlisted", "malformed", "unauthorized", "denied", "unsupported"
]] = {
    NOT_FOUND: "not_found",
    INCOMPLETE: "incomplete",
    REGISTRY_UNLISTED: "registry_unlisted",
    MALFORMED: "malformed",
    UNAUTHORIZED: "unauthorized",
    DENIED: "denied",
    UNSUPPORTED: "unsupported",
}


def encode(frame: Frame) -> bytes:
    """The tag, then the postcard, the error's JSON, or nothing."""
    if isinstance(frame, BlobVariant):
        return _codec.payload(BLOB, frame.blob, write_blob)
    if isinstance(frame, PublishedVariant):
        return _codec.payload(PUBLISHED, frame.published, write_published)
    if isinstance(frame, ErrorVariant):
        return _codec.error_payload(ERROR, frame.error)
    return tagged(_BARE[frame])


def decode(data: bytes) -> Frame:
    """A frame out of its payload; a tag that names no variant is
    `unexpected_tag`."""
    tag, rest = split_tag(data)
    if tag == BLOB:
        return BlobVariant(blob=_codec.body(rest, read_blob))
    if tag == PUBLISHED:
        return PublishedVariant(published=_codec.body(rest, read_published))
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    bare = _BY_TAG.get(tag)
    if bare is None:
        raise DecodeError("unexpected_tag", tag)
    return bare
