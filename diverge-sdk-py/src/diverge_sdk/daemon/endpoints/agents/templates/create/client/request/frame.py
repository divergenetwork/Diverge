"""What a client's request frame carries for an agent templates create."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import is_none
from diverge_sdk.daemon.endpoints.agents.templates.agent_type import Template
from diverge_sdk.shared.relay import Relay
from diverge_sdk.shared.via import Via
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Template):
    """Ask the daemon to make an agent template.

    The template and nothing else, flat: its members are the request's.
    There is no name to choose, since the template's id is its hash, and
    no mounts of the agent's own, since those are an agent's create's.
    The daemon answers the id whether the template is new or was made
    before, so a caller that creates the same template twice holds
    one."""

    relay: Relay | None = Field(default=None, exclude_if=is_none)
    """Served by another daemon: see `Relay`. Absent, served here."""
    via: Via | None = Field(default=None, exclude_if=is_none)
    """Asked for others: see `Via`. Absent, the account asks for itself."""


TAG = 9
"""This frame's tag among the scope-opening requests: one byte at the
front of the payload, which is what tells a reader which request it
holds. See the table in `daemon.endpoints` for the whole allocation."""


def encode(frame: Frame) -> bytes:
    """The tag, then the template's own JSON, the very bytes its id is the
    hash of."""
    return tagged(TAG, json(frame))


def decode(data: bytes) -> Frame:
    """The frame out of its payload: the tag checked, then the JSON."""
    tag, rest = split_tag(data)
    if tag != TAG:
        raise DecodeError("unexpected_tag", tag)
    return parse(Frame, rest)
