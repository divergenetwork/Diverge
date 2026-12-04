"""What a stat says about one volume."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model
from diverge_sdk.wire import postcard

from ....list.server.response.volume import Volume, read_volume, write_volume

__all__ = ["Stat", "write_stat", "read_stat"]


class Stat(Model):
    """What a listing says about a volume, and the two things it does not.

    `volume` is the listing's own record of it; `bytes_used` and
    `dirhash` are what a listing leaves out, because each costs a walk
    of the volume and a stat pays for one volume's walk on purpose.

    Nested rather than flattened, so there is one definition of what a
    listing says. Postcard writes a nested struct as its fields in
    place, so the wire reads `name`, `bytes`, `created`, `mode`,
    `provided`, then the two fields of its own."""

    volume: Volume
    """The volume as a listing reports it."""
    bytes_used: int = Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)
    """How much of it is in use, in BYTES: the one field of a volume that
    changes on its own, as of the moment the provider walked it."""
    dirhash: str
    """The hash of the volume's content, at the time of the stat: the
    string Go's `golang.org/x/mod/sumdb/dirhash` returns from
    `HashDir(root, "", Hash1)` for the volume's root (`h1:` and the
    standard base64 of a SHA-256 over one line per file beneath the
    root that is not a directory, sorted bytewise by its `/`-joined
    path: the file's SHA-256 in lowercase hexadecimal, two spaces, the
    path, a newline; a symbolic link is a file, opened through the
    link). Two stats with one `dirhash` have one content between
    them, on any provider."""


def write_stat(writer: postcard.Writer, stat: Stat) -> None:
    """A stat as postcard writes it: the volume's fields in place, then
    `bytes_used` and `dirhash`."""
    write_volume(writer, stat.volume)
    writer.varint(stat.bytes_used).string(stat.dirhash)


def read_stat(reader: postcard.Reader) -> Stat:
    """A stat out of postcard."""
    volume = read_volume(reader)
    used = reader.varint()
    return Stat(volume=volume, bytes_used=used, dirhash=reader.string())
