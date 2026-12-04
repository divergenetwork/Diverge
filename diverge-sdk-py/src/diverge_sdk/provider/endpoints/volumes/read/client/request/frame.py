"""What a client's request frame carries for a volume read."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.wire import postcard
from diverge_sdk.wire.decode import DecodeError, split_tag

from ..... import _postcard

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Model):
    """Read one file out of a volume: a name from a listing and a file
    inside it.

    On the wire the tag, then postcard: the name, then the path, a count
    and each component."""

    name: str
    """Which volume, by the name a listing gave it."""
    path: list[str]
    """The file, as path components from the volume's root. At least
    one component, and every component a name (see `names`)."""


TAG = 5
"""This frame's tag among the scope-opening requests; see the table in
`provider.endpoints`."""


def _string(writer: postcard.Writer, value: str) -> None:
    writer.string(value)


def _read_string(reader: postcard.Reader) -> str:
    return reader.string()


def _read(reader: postcard.Reader) -> Frame:
    name = reader.string()
    return Frame(name=name, path=reader.seq(_read_string))


def encode(frame: Frame) -> bytes:
    """The tag, then the frame as postcard."""
    return _postcard.Writer().u8(TAG).string(frame.name).seq(frame.path, _string).finish()


def decode(data: bytes) -> Frame:
    """The request out of its payload: the tag checked, then postcard."""
    tag, rest = split_tag(data)
    if tag != TAG:
        raise DecodeError("unexpected_tag", tag)
    return _postcard.decode(rest, _read)
