"""What a client's request frame carries for an upload."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, TypeAdapter

from diverge_sdk._model import Model, is_none
from diverge_sdk.daemon.reference.volume import Volume
from diverge_sdk.shared.relay import Relay
from diverge_sdk.shared.via import Via
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

__all__ = ["Frame", "FRAME", "File", "Directory", "TAG", "encode", "decode"]


class File(Model):
    """One file."""

    kind: Literal["file"] = "file"
    volume: Volume
    """The volume: see `reference.Volume`."""
    path: list[str]
    """The file's destination, as components from the volume's root; at
    least one, each a name: not empty, not `.` or `..`, holding no `/`
    and no NUL. Replaced whole, every parent made."""
    relay: Relay | None = Field(default=None, exclude_if=is_none)
    """Served by another daemon, as one of the accounts this daemon holds
    on it: see `Relay`. Absent, served here."""
    via: Via | None = Field(default=None, exclude_if=is_none)
    """Asked for others: see `Via`. Absent, the account asks for itself."""


class Directory(Model):
    """One directory of files."""

    kind: Literal["directory"] = "directory"
    volume: Volume
    """The volume: see `reference.Volume`."""
    path: list[str]
    """The directory's destination, as components from the volume's
    root; empty, the root itself. Each a name, as a file's."""
    files: list[str]
    """The paths of its files, from the directory's root."""
    relay: Relay | None = Field(default=None, exclude_if=is_none)
    """Served by another daemon, as one of the accounts this daemon holds
    on it: see `Relay`. Absent, served here."""
    via: Via | None = Field(default=None, exclude_if=is_none)
    """Asked for others: see `Via`. Absent, the account asks for itself."""


Frame = Annotated[File | Directory, Field(discriminator="kind")]
"""Ask the daemon to put files into a volume: one file at a path, or a
directory of files at a path.

JSON-tagged by `kind`. A `File` names the file's destination, and the
daemon opens one content channel for it. A `Directory` names the
directory's destination and every file in it, by path from the
directory's root, `/`-separated, no component empty, `.` or `..`, no
path twice, and at least one; the daemon opens one content channel per
path, and each file lands at the destination joined with its path."""

FRAME: TypeAdapter[File | Directory] = TypeAdapter(Frame)

TAG = 74
"""This frame's tag among the scope-opening requests: one byte at the
front of the payload, which is what tells a reader which request it
holds. See the table in `daemon.endpoints` for the whole allocation."""


def encode(frame: File | Directory) -> bytes:
    """The tag, then the frame as JSON, `kind` first."""
    return tagged(TAG, json(frame, FRAME))


def decode(data: bytes) -> File | Directory:
    """The frame out of its payload: the tag checked, then the JSON."""
    tag, rest = split_tag(data)
    if tag != TAG:
        raise DecodeError("unexpected_tag", tag)
    return parse(FRAME, rest)
