"""What a client's request frame carries for a volume create."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model
from diverge_sdk.wire import postcard
from diverge_sdk.wire.decode import DecodeError, split_tag

from ..... import _postcard
from ....mode import Mode, read_mode, write_mode

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Model):
    """Make a volume: a name, a size, and a mode.

    On the wire the tag, then postcard: the name, `bytes` a varint,
    `mode` its discriminant."""

    name: str
    """What to call it: the handle every later request names it by,
    and what a listing reports. A name the caller already has a volume
    by is the provider's error."""
    bytes: int = Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)
    """How big it is, in BYTES: what the provider reserves for it, held
    to `create_capacity`."""
    mode: Mode
    """What becomes of a change to it: see `Mode`. A mode whose `create`
    capability the provider does not hold out is answered
    `mode_unsupported`."""


TAG = 10
"""This frame's tag among the scope-opening requests; see the table in
`provider.endpoints`."""


def _read(reader: postcard.Reader) -> Frame:
    name = reader.string()
    size = reader.varint()
    return Frame(name=name, bytes=size, mode=read_mode(reader))


def encode(frame: Frame) -> bytes:
    """The tag, then the frame as postcard."""
    writer = _postcard.Writer().u8(TAG).string(frame.name).varint(frame.bytes)
    write_mode(writer, frame.mode)
    return writer.finish()


def decode(data: bytes) -> Frame:
    """The request out of its payload: the tag checked, then postcard."""
    tag, rest = split_tag(data)
    if tag != TAG:
        raise DecodeError("unexpected_tag", tag)
    return _postcard.decode(rest, _read)
