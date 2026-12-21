"""What a client's request frame carries for a create."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Model, is_none
from diverge_sdk.daemon.agent_log.identity import Identity
from diverge_sdk.provider.endpoints.volumes.mode import Mode
from diverge_sdk.shared.relay import Relay
from diverge_sdk.shared.via import Via
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Model):
    """Ask the daemon to create a volume on a provider, as the provider
    protocol's `volumes.create` takes one: a name of the caller's
    choosing, how many bytes it reserves, and its mode. A name a volume of
    that provider's has already is refused."""

    provider: Identity
    """The provider to make it on: see `Identity`."""
    name: str
    """What to call it: the name the provider lists it under from then on,
    and the whole of how it is named. What a provider accepts as a name is
    the provider's to state."""
    bytes: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """How many bytes it reserves, to start with; an `edit` changes it later."""
    mode: Mode
    """The mode it starts in: `persistent`, `ephemeral` or `read_only`, as
    the provider's `Mode` states each."""
    relay: Relay | None = Field(default=None, exclude_if=is_none)
    """Served by another daemon: see `Relay`. Absent, served here."""
    via: Via | None = Field(default=None, exclude_if=is_none)
    """Asked for others: see `Via`. Absent, the account asks for itself."""


TAG = 65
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
