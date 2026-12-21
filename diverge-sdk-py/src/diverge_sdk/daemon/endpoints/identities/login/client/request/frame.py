"""What a client's request frame carries for identities login."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model, is_none
from diverge_sdk.shared.relay import Relay
from diverge_sdk.shared.via import Via
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Model):
    """Ask the daemon to sign an identity in on its host, as `diverge
    identities login` signs one in on the host it runs on: by the
    device authorization grant."""

    issuer: str
    """The issuer, exactly as its discovery document names it."""
    subject: str
    """The subject to sign in as: the `sub` the approval must name."""
    client_id: str
    """The public client the daemon signs in as at the issuer."""
    scope: str | None = Field(default=None, exclude_if=is_none)
    """The scope asked for, space-separated; `openid` and
    `offline_access` are added where it lacks them. Absent, those two
    alone."""
    resource: str | None = Field(default=None, exclude_if=is_none)
    """What the access token is for, RFC 8707's `resource`. Absent, the
    issuer's own choice."""
    relay: Relay | None = Field(default=None, exclude_if=is_none)
    """Served by another daemon: see `Relay`. Absent, served here."""
    via: Via | None = Field(default=None, exclude_if=is_none)
    """Asked for others: see `Via`. Absent, the account asks for itself."""


TAG = 128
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
