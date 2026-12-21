"""What a client's request frame carries for an edit."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model, is_none
from diverge_sdk.daemon.patch.operation import Patch
from diverge_sdk.daemon.reference.volume import Volume
from diverge_sdk.shared.relay import Relay
from diverge_sdk.shared.via import Via
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Model):
    """Ask the daemon to change a volume: a patch to its editable members —
    how many bytes it reserves, its mode — as the provider protocol's
    `volumes.edit` changes them. The patch is applied to the volume's
    `Editable` document, as the provider lists it; a result that differs
    is asked of the provider as one edit — a size the provider refuses
    changes the mode no more than the size — and one that does not is
    `Edited` with nothing asked."""

    volume: Volume
    """The volume: see `reference.Volume`."""
    patch: Patch
    """The patch: see `Patch`, and `Editable` for the document it is applied
    to. Empty, nothing changes."""
    relay: Relay | None = Field(default=None, exclude_if=is_none)
    """Served by another daemon: see `Relay`. Absent, served here."""
    via: Via | None = Field(default=None, exclude_if=is_none)
    """Asked for others: see `Via`. Absent, the account asks for itself."""


TAG = 69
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
