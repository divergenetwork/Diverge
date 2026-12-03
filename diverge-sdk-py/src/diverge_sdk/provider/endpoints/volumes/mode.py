"""The three modes a volume is in: persistent, ephemeral, or read only."""

from __future__ import annotations

from typing import Literal, get_args

from diverge_sdk.wire import postcard

__all__ = ["Mode", "MODES", "write_mode", "read_mode"]

Mode = Literal["persistent", "ephemeral", "read_only"]
"""What becomes of a change to a volume (kept, discarded, or never
made) and so who may hold the volume at once.

A fact of the volume: stated by a `create`, reported by a listing,
changed only by an `edit` under the exclusive hold, and never a mount's
or a FUSE serve's to change. Each STATES the mode it means the volume to
have, and a volume in another mode refuses it (`VolumeMode`), so that
every container that mounts the volume and every FUSE serve of it runs
under the mode it meant.

| mode | a container's writes | a FUSE serve's mutations | at rest (`write`) | who may hold it |
|------|----------------------|--------------------------|-------------------|-----------------|
| `persistent` | in the volume when the container ends | in the volume | the file lands | any number of running containers at once, or ONE FUSE serve, never both |
| `ephemeral` | discarded with the container | taken into a layer of the serve's own, discarded at the finish | the file lands | any number of containers and FUSE serves at once |
| `read_only` | refused inside the container | refused, `read_only` | the file lands | any number of containers and FUSE serves at once |

That is the MOST a mode allows; how much of it a provider does for each
mode is its `info`'s capability for the mode, and a run or a FUSE serve
that would be one holder more than the provider allows is refused.
Nothing examines, reads, writes, walks, resizes or deletes a volume
while anything holds it.

On the wire one postcard varint (`0` persistent, `1` ephemeral, `2`
read only) wherever a volume frame carries it; the strings as JSON. The
Rust's default is `persistent`."""

MODES: tuple[Mode, ...] = get_args(Mode)
"""The modes in discriminant order."""


def write_mode(writer: postcard.Writer, mode: Mode) -> None:
    """A mode as postcard writes it: its discriminant, one varint."""
    writer.varint(MODES.index(mode))


def read_mode(reader: postcard.Reader) -> Mode:
    """A mode out of postcard: a discriminant that is none of the three
    is the `varint` error."""
    index = reader.varint()
    if index >= len(MODES):
        raise postcard.PostcardError("varint")
    return MODES[index]
