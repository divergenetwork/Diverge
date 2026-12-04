"""What a client's request frame carries for a volume FUSE serve."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model
from diverge_sdk.wire import postcard
from diverge_sdk.wire.decode import DecodeError, split_tag

from ..... import _postcard
from ....mode import Mode, read_mode, write_mode

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Model):
    """Serve a volume: hold it mounted, and answer a FUSE mount's asks
    from it for as long as the scope is open.

    On the wire the tag, then postcard: the name, `mode` its
    discriminant, `overlay_disk` a varint."""

    name: str
    """Which volume, by the name a listing gave it."""
    mode: Mode
    """The mode the FUSE serve means the volume to have. A volume in
    another mode refuses the FUSE serve, `volume_mode`."""
    overlay_disk: int = Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)
    """For an ephemeral volume, the most BYTES the FUSE serve's own layer
    may take, reserved against the provider's `fuse_disk` cap while the
    serve continues; a provider that cannot set it aside refuses the
    FUSE serve. For a volume in any other mode it has no effect."""


TAG = 8
"""This frame's tag among the scope-opening requests; see the table in
`provider.endpoints`."""


def _read(reader: postcard.Reader) -> Frame:
    name = reader.string()
    mode = read_mode(reader)
    return Frame(name=name, mode=mode, overlay_disk=reader.varint())


def encode(frame: Frame) -> bytes:
    """The tag, then the frame as postcard."""
    writer = _postcard.Writer().u8(TAG).string(frame.name)
    write_mode(writer, frame.mode)
    return writer.varint(frame.overlay_disk).finish()


def decode(data: bytes) -> Frame:
    """The request out of its payload: the tag checked, then postcard."""
    tag, rest = split_tag(data)
    if tag != TAG:
        raise DecodeError("unexpected_tag", tag)
    return _postcard.decode(rest, _read)
