"""What a client's request frame carries for a volume edit."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.wire import postcard
from diverge_sdk.wire.decode import DecodeError, split_tag

from ..... import _postcard
from .change import Change, read_change, write_change

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Model):
    """Change a volume's reserved size, its mode, or both.

    On the wire the tag, then postcard: the name, then the change."""

    name: str
    """Which volume, by the name a listing gave it."""
    change: Change
    """What to change: see `Change`."""


TAG = 12
"""This frame's tag among the scope-opening requests; see the table in
`provider.endpoints`."""


def _read(reader: postcard.Reader) -> Frame:
    name = reader.string()
    return Frame(name=name, change=read_change(reader))


def encode(frame: Frame) -> bytes:
    """The tag, then the frame as postcard."""
    writer = _postcard.Writer().u8(TAG).string(frame.name)
    write_change(writer, frame.change)
    return writer.finish()


def decode(data: bytes) -> Frame:
    """The request out of its payload: the tag checked, then postcard."""
    tag, rest = split_tag(data)
    if tag != TAG:
        raise DecodeError("unexpected_tag", tag)
    return _postcard.decode(rest, _read)
