"""What a listing says about one volume."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model
from diverge_sdk.wire import postcard

from ....mode import Mode, read_mode, write_mode

__all__ = ["Volume", "key", "write_volume", "read_volume"]


class Volume(Model):
    """A directory a caller may mount, under the name a provider gave it:
    what to call it, how big it is, how old it is, what becomes of a
    change to it, and whether the provider provides it as it is. That is
    the whole of what a listing says about one; how much of it is used
    and the hash of its content are a `stat` away, since each costs a
    walk of the volume. A volume carries no path: everything a caller
    does with one goes through its name.

    On the wire, postcard: the members in this order, `bytes` and
    `created` varints, `mode` its discriminant, `provided` one byte."""

    name: str
    """What to call this volume, and how to ask for it: a label, and the
    only handle. Means nothing outside the provider that published it."""
    bytes: int = Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)
    """How big it is, in BYTES: what the provider reserved for it."""
    created: int = Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)
    """When the volume came into being, in SECONDS since the Unix
    epoch."""
    mode: Mode
    """What becomes of a change to it: see `Mode`."""
    provided: bool
    """Whether the provider provides the volume as it is: one a caller
    may not delete or edit, answered `provided` if it tries."""


def key(volume: Volume) -> str:
    """Keyed by name: the one handle a volume has."""
    return volume.name


def write_volume(writer: postcard.Writer, volume: Volume) -> None:
    """A volume as postcard writes it."""
    writer.string(volume.name).varint(volume.bytes).varint(volume.created)
    write_mode(writer, volume.mode)
    writer.bool(volume.provided)


def read_volume(reader: postcard.Reader) -> Volume:
    """A volume out of postcard."""
    name = reader.string()
    size = reader.varint()
    created = reader.varint()
    mode = read_mode(reader)
    provided = reader.bool()
    return Volume(name=name, bytes=size, created=created, mode=mode, provided=provided)
