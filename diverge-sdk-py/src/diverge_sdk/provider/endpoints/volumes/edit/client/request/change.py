"""What an edit changes: the size, the mode, or both."""

from __future__ import annotations

from pydantic import Field, TypeAdapter

from diverge_sdk._model import Model, Strict
from diverge_sdk.wire import postcard

from ....mode import Mode, read_mode, write_mode

__all__ = ["Change", "CHANGE", "Bytes", "ModeVariant", "Both", "BothChange", "write_change", "read_change"]


class Bytes(Strict):
    """A new size, in BYTES: what the provider reserves for the volume
    from now on. Larger is held to `edit_capacity`; smaller than what
    the volume holds is `content_too_large`. Index `0`."""

    Bytes: int = Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)


class ModeVariant(Strict):
    """A new mode: see `Mode`. Index `1`."""

    Mode: Mode


class BothChange(Model):
    """A new size and a new mode, at once."""

    bytes: int = Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)
    """The new size, in BYTES."""
    mode: Mode
    """The new mode."""


class Both(Strict):
    """A new size and a new mode, at once: both or neither. Index `2`."""

    Both: BothChange


Change = Bytes | ModeVariant | Both
"""What an edit changes: the size, the mode, or both at once, each
change made whole or not at all. As JSON serde's own names, `Bytes`,
`Mode`, `Both`; on the wire postcard: the variant's index, then its
content."""

CHANGE: TypeAdapter[Change] = TypeAdapter(Change)

_BYTES = 0
_MODE = 1
_BOTH = 2


def write_change(writer: postcard.Writer, change: Change) -> None:
    """A change as postcard writes it: the index, then the content."""
    if isinstance(change, Bytes):
        writer.varint(_BYTES).varint(change.Bytes)
    elif isinstance(change, ModeVariant):
        writer.varint(_MODE)
        write_mode(writer, change.Mode)
    else:
        writer.varint(_BOTH).varint(change.Both.bytes)
        write_mode(writer, change.Both.mode)


def read_change(reader: postcard.Reader) -> Change:
    """A change out of postcard: an index that is none of the three is
    the `varint` error."""
    index = reader.varint()
    if index == _BYTES:
        return Bytes(Bytes=reader.varint())
    if index == _MODE:
        return ModeVariant(Mode=read_mode(reader))
    if index == _BOTH:
        size = reader.varint()
        return Both(Both=BothChange(bytes=size, mode=read_mode(reader)))
    raise postcard.PostcardError("varint")
