"""What a client's request frame carries for an image stat."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.wire import postcard
from diverge_sdk.wire.decode import DecodeError, split_tag

from .... import _codec

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Model):
    """Examine one image in the caller's Store: what it was built from.

    The one member is an image's digest from a listing. A caller cannot
    examine an image it does not own, and cannot probe for what exists
    by asking and reading the error: the provider resolves a digest
    against the caller's own Store, and nothing else. Postcard after the
    tag, as the rest of the Store's requests are."""

    digest: str
    """Which image, by its manifest digest, `<algorithm>:<hex>`."""


TAG = 15
"""This frame's tag among the scope-opening requests. See the table in
`provider.endpoints`."""


def _write(writer: postcard.Writer, frame: Frame) -> None:
    writer.string(frame.digest)


def _read(reader: postcard.Reader) -> Frame:
    return Frame(digest=reader.string())


def encode(frame: Frame) -> bytes:
    """The tag, then the frame as postcard."""
    return _codec.payload(TAG, frame, _write)


def decode(data: bytes) -> Frame:
    """The tag checked, then the postcard read."""
    tag, rest = split_tag(data)
    if tag != TAG:
        raise DecodeError("unexpected_tag", tag)
    return _codec.body(rest, _read)
