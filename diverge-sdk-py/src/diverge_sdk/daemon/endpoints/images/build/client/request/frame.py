"""What a client's request frame carries for an image build."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model, is_none
from diverge_sdk.daemon.agent_log.identity import Identity
from diverge_sdk.shared.platform import Some
from diverge_sdk.shared.relay import Relay
from diverge_sdk.shared.via import Via
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

from .context import Context

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Model):
    """Ask the daemon to build an image on a provider: the provider's
    `images.build`, asked by the daemon as itself. See `build` for where
    the image goes and what the request is judged by."""

    provider: Identity
    """The provider to build on, and whose Store of the daemon's the image
    goes into: see `Identity`."""
    containerfile: str
    """The Containerfile, whole, as text: what the build runs."""
    context: Context | None = Field(default=None, exclude_if=is_none)
    """The directory the build reads from: see `Context`. Absent, none, and a
    Containerfile that copies from its context fails."""
    platforms: Some
    """The platforms to build for: one or more, each once, each a platform
    string such as `linux/amd64`. Required. One the provider does not
    build for — one its `images.store.build` does not list — is
    `platform_unsupported`, and nothing is built."""
    relay: Relay | None = Field(default=None, exclude_if=is_none)
    """Served by another daemon: see `Relay`. Absent, served here."""
    via: Via | None = Field(default=None, exclude_if=is_none)
    """Asked for others: see `Via`. Absent, the account asks for itself."""


TAG = 157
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
