"""What a client's request frame carries for a volume stat."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.wire import postcard
from diverge_sdk.wire.decode import DecodeError, split_tag

from ..... import _postcard

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Model):
    """Examine one volume: name it, and the provider answers what a listing
    says of it, how much of it is in use, and the hash of its content.

    On the wire the tag, then postcard: the name, a varint length and
    its UTF-8."""

    name: str
    """Which volume, by the name a listing gave it. Names mean nothing
    outside the provider that published them."""


TAG = 4
"""This frame's tag among the scope-opening requests; see the table in
`provider.endpoints`."""


def _read(reader: postcard.Reader) -> Frame:
    return Frame(name=reader.string())


def encode(frame: Frame) -> bytes:
    """The tag, then the frame as postcard."""
    return _postcard.Writer().u8(TAG).string(frame.name).finish()


def decode(data: bytes) -> Frame:
    """The request out of its payload: the tag checked, then postcard.
    Bytes after the name are left unread, as `postcard::from_bytes`
    leaves them."""
    tag, rest = split_tag(data)
    if tag != TAG:
        raise DecodeError("unexpected_tag", tag)
    return _postcard.decode(rest, _read)
