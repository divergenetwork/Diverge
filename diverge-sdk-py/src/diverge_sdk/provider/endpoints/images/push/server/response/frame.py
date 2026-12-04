"""What a server's response frame carries for an image push."""

from __future__ import annotations

from typing import Literal

from pydantic import TypeAdapter

from diverge_sdk._model import Strict
from diverge_sdk.shared import error as shared_error
from diverge_sdk.wire.decode import DecodeError, split_tag
from diverge_sdk.wire.encode import tagged

from .... import _codec
from .blob import Blob, read_blob, write_blob
from .exists import Exists, read_exists, write_exists
from .pushed import Pushed, read_pushed, write_pushed

__all__ = ["Frame", "FRAME", "BlobVariant", "PushedVariant", "ExistsVariant", "ErrorVariant", "encode", "decode"]


class BlobVariant(Strict):
    """A blob pulled from the caller and verified. Tag `0`."""

    blob: Blob


class PushedVariant(Strict):
    """The image is in the caller's Store. Tag `1`."""

    pushed: Pushed


class ExistsVariant(Strict):
    """The caller already owns the digest and holds every platform named,
    and nothing moved. Tag `2`."""

    exists: Exists


class ErrorVariant(Strict):
    """A failure. Tag `8`."""

    error: shared_error.Error


_Bare = Literal["insufficient_capacity", "unavailable", "proof_failed", "malformed", "unsupported", "platform_not_found"]

Frame = (
    BlobVariant
    | PushedVariant
    | ExistsVariant
    | Literal["insufficient_capacity"]
    | Literal["unavailable"]
    | Literal["proof_failed"]
    | Literal["malformed"]
    | Literal["unsupported"]
    | ErrorVariant
    | Literal["platform_not_found"]
)
"""A blob pulled; the image pushed; the word that the caller owns it
already; a refusal; or the news that the provider could not push it.
Zero or more `blob` frames, then exactly one of the rest, then the
finish. A payload leads with one byte saying which (`0` `blob`, `1`
`pushed`, `2` `exists`, `3` `insufficient_capacity`, `4` `unavailable`,
`5` `proof_failed`, `6` `malformed`, `7` `unsupported`, `8` `error`, `9`
`platform_not_found`) and the rest is the postcard, the error's JSON, or
nothing. The refusals are answers, not errors: `insufficient_capacity`,
no room by the sizes the manifest declares; `unavailable`, no registry
the provider uses serves the image and the caller did not supply all of
it; `proof_failed`, the caller supplied it and did not prove it holds
it, and what the attempt brought in is removed; `malformed`, a manifest
that does not parse, a media type the provider does not take, or a size
or a digest that does not match; `unsupported`, no Store;
`platform_not_found`, a platform named is not in the image."""

FRAME: TypeAdapter[Frame] = TypeAdapter(Frame)

BLOB = 0
PUSHED = 1
EXISTS = 2
INSUFFICIENT_CAPACITY = 3
UNAVAILABLE = 4
PROOF_FAILED = 5
MALFORMED = 6
UNSUPPORTED = 7
ERROR = 8
PLATFORM_NOT_FOUND = 9

_BARE: dict[str, int] = {
    "insufficient_capacity": INSUFFICIENT_CAPACITY,
    "unavailable": UNAVAILABLE,
    "proof_failed": PROOF_FAILED,
    "malformed": MALFORMED,
    "unsupported": UNSUPPORTED,
    "platform_not_found": PLATFORM_NOT_FOUND,
}

_BY_TAG: dict[int, _Bare] = {
    INSUFFICIENT_CAPACITY: "insufficient_capacity",
    UNAVAILABLE: "unavailable",
    PROOF_FAILED: "proof_failed",
    MALFORMED: "malformed",
    UNSUPPORTED: "unsupported",
    PLATFORM_NOT_FOUND: "platform_not_found",
}


def encode(frame: Frame) -> bytes:
    """The tag, then the postcard, the error's JSON, or nothing."""
    if isinstance(frame, BlobVariant):
        return _codec.payload(BLOB, frame.blob, write_blob)
    if isinstance(frame, PushedVariant):
        return _codec.payload(PUSHED, frame.pushed, write_pushed)
    if isinstance(frame, ExistsVariant):
        return _codec.payload(EXISTS, frame.exists, write_exists)
    if isinstance(frame, ErrorVariant):
        return _codec.error_payload(ERROR, frame.error)
    return tagged(_BARE[frame])


def decode(data: bytes) -> Frame:
    """A frame out of its payload; a tag that names no variant is
    `unexpected_tag`."""
    tag, rest = split_tag(data)
    if tag == BLOB:
        return BlobVariant(blob=_codec.body(rest, read_blob))
    if tag == PUSHED:
        return PushedVariant(pushed=_codec.body(rest, read_pushed))
    if tag == EXISTS:
        return ExistsVariant(exists=_codec.body(rest, read_exists))
    if tag == ERROR:
        return ErrorVariant(error=shared_error.decode(rest))
    bare = _BY_TAG.get(tag)
    if bare is None:
        raise DecodeError("unexpected_tag", tag)
    return bare
