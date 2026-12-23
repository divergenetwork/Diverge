"""What a client's request frame carries for an agents delete_external."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model, is_empty, is_none
from diverge_sdk.civilization import reference
from diverge_sdk.civilization.endpoints.civilizations.id import CivilizationId
from diverge_sdk.civilization.reference.remote import Remote
from diverge_sdk.shared.relay import Relay
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Model):
    """Ask the civilization to delete its record of an agent held on another
    civilization, and to ask that civilization once to delete it there.

    The Rust's `remote`, a `Remote`, is flattened: `civilization` and `route`
    are this object's own, and `remote` reads them back as one."""

    agent: reference.Agent
    """The agent: by its name, or by its template and its index, which
    also reach an agent deleted since. See `reference.Agent`."""
    civilization: CivilizationId
    """The civilization the record is of, as the agent's `external` names it:
    see `Remote.civilization`."""
    route: list[CivilizationId] = Field(default_factory=list[CivilizationId], exclude_if=is_empty)
    """The route to it, as the agent's `external` names it: see
    `Remote.route`. Absent when empty."""
    relay: Relay | None = Field(default=None, exclude_if=is_none)
    """Served by another civilization: see `Relay`. Absent, served here."""

    @property
    def remote(self) -> Remote:
        """The civilization the record is of, and the route to it, as one
        `Remote`."""
        return Remote(civilization=self.civilization, route=list(self.route))


TAG = 194
"""This frame's tag among the scope-opening requests: one byte at the
front of the payload, which is what tells a reader which request it
holds. See the table in `civilization.endpoints` for the whole allocation."""


def encode(frame: Frame) -> bytes:
    """The tag, then the frame as JSON."""
    return tagged(TAG, json(frame))


def decode(data: bytes) -> Frame:
    """The frame out of its payload: the tag checked, then the JSON."""
    tag, rest = split_tag(data)
    if tag != TAG:
        raise DecodeError("unexpected_tag", tag)
    return parse(Frame, rest)
