"""What a client's request frame carries for a daemons edit."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Strict, is_none
from diverge_sdk.daemon.endpoints.daemons.id import DaemonId
from diverge_sdk.shared.relay import Relay
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Strict):
    """Ask the daemon to change a record's description, by its ID: given, it
    replaces the record's; absent, it is left. Nothing else of a record
    changes: what it reaches and as whom is its ID — see `DaemonId` — so
    reaching elsewhere is a delete and an add, with another ID, and its
    tags change by tag and untag. A request naming any other member does
    not parse."""

    id: DaemonId
    """The record, by its ID."""
    description: str | None = Field(default=None, exclude_if=is_none)
    """The description, in place of the record's."""
    relay: Relay | None = Field(default=None, exclude_if=is_none)
    """Served by another daemon: see `Relay`. Absent, served here."""


TAG = 131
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
