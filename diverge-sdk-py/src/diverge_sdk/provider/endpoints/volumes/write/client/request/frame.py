"""What a client's request frame carries for a volume write."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.wire import postcard
from diverge_sdk.wire.decode import DecodeError, split_tag

from ..... import _postcard

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Model):
    """Write one file into a volume: a name from a listing and a
    destination inside it. Carries no content: the provider asks for the
    bytes on a channel of its own once it holds the volume. No offset and
    no length: a write replaces whatever is at the path, whole.

    On the wire the tag, then postcard: the name, then the path, a count
    and each component."""

    name: str
    """Which volume, by the name a listing gave it."""
    path: list[str]
    """The destination, as path components from the volume's root. At
    least one component, and every component a name. A parent that does
    not exist is made; one that exists and is not a directory is the
    provider's error."""


TAG = 6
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
