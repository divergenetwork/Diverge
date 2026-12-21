"""What a client's request frame carries for a transfer."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model, is_none
from diverge_sdk.daemon import reference
from diverge_sdk.daemon.transfer import Destination
from diverge_sdk.shared.relay import Relay
from diverge_sdk.shared.via import Via
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Model):
    """Ask the daemon to copy a file or a directory out of an agent's
    container to a destination: see `Destination` for what lands
    where."""

    agent: reference.Agent
    """The agent: by its name, or by its template and its index. See
    `reference.Agent`."""
    path: list[str]
    """The file or directory to copy, as components from the container's
    root: empty, the whole root. Each component a name: not empty, not
    `.` or `..`, holding no `/` and no NUL."""
    to: Destination
    """Where it lands: see `Destination`."""
    relay: Relay | None = Field(default=None, exclude_if=is_none)
    """Served by another daemon: see `Relay`. Absent, served here."""
    via: Via | None = Field(default=None, exclude_if=is_none)
    """Asked for others: see `Via`. Absent, the account asks for itself."""


TAG = 61
"""This frame's tag among the scope-opening requests: one byte at the
front of the payload, which is what tells a reader which request it
holds. See the table in `daemon.endpoints` for the whole allocation."""


def encode(frame: Frame) -> bytes:
    """The tag, then the frame as JSON, as every request of the daemon's
    is."""
    return tagged(TAG, json(frame))


def decode(data: bytes) -> Frame:
    """The frame out of its payload: the tag checked, then the JSON."""
    tag, rest = split_tag(data)
    if tag != TAG:
        raise DecodeError("unexpected_tag", tag)
    return parse(Frame, rest)
