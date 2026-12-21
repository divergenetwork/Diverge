"""What a client's request frame carries for a volume FUSE serve."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Model, is_none
from diverge_sdk.provider.endpoints.volumes.mode import Mode
from diverge_sdk.daemon.reference.volume import Volume
from diverge_sdk.shared.relay import Relay
from diverge_sdk.shared.via import Via
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Model):
    """Ask the daemon to serve a volume over FUSE: the provider's
    `volumes.fuse_serve` request, the volume named as the daemon names
    one. See `fuse_serve` for what answers it and what the scope then
    carries."""

    volume: Volume
    """The volume: see `reference.Volume`."""
    mode: Mode
    """The mode the volume is meant to be in. A volume in another mode is
    refused, with the mode it is in."""
    overlay_disk: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)] | None = Field(default=None, exclude_if=is_none)
    """The most bytes the serve's own layer may hold, for an ephemeral
    volume, whose changes land in that layer and go with the serve.
    Absent, none: what a persistent or a read-only volume states."""
    relay: Relay | None = Field(default=None, exclude_if=is_none)
    """Served by another daemon: see `Relay`. Absent, served here."""
    via: Via | None = Field(default=None, exclude_if=is_none)
    """Asked for others: see `Via`. Absent, the account asks for itself."""


TAG = 158
"""This frame's tag among the scope-opening requests: one byte at the
front of the payload, which is what tells a reader which request it
holds. See the table in `daemon.endpoints` for the whole allocation."""


def encode(frame: Frame) -> bytes:
    """The tag, then the frame as JSON."""
    return tagged(TAG, json(frame))


def decode(data: bytes) -> Frame:
    """The frame out of its payload: the tag checked, then the JSON."""
    tag, rest = split_tag(data)
    if tag != TAG:
        raise DecodeError("unexpected_tag", tag)
    return parse(Frame, rest)
