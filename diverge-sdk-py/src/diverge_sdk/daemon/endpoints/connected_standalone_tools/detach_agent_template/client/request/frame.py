"""What a client's request frame carries for a detach."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model, is_none
from diverge_sdk.daemon import reference
from diverge_sdk.shared.relay import Relay
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Model):
    """Ask the daemon to detach a connected tool from every agent of a
    template.

    The tool's name is the one its `create` gave it; the template is
    named by its id. Detaching is idempotent: a tool not attached to the
    template is not attached to it after, and the daemon says so as it
    says it of a detach that took a tool off. Every agent of the
    template loses the tool at that instant, unless attached to it
    directly as well: a running one's proxy serves it no more, the agent
    is told its tool list changed, and a call in flight to the tool is
    answered still."""

    tool: reference.ConnectedStandaloneTool
    """The connected tool: by its name, as its create gave it, or by the
    daemon it is on, the tool as that daemon names it, and its index,
    which name it once and for all. See
    `reference.ConnectedStandaloneTool`."""

    template: str
    """The agent template, by its id: the hash every agent made from it
    carries as its `template`. See `templates`."""

    relay: Relay | None = Field(default=None, exclude_if=is_none)
    """Served by another daemon: see `Relay`. Absent, served here."""


TAG = 156
"""This frame's tag among the scope-opening requests: one byte at the
front of the payload, which is what tells a reader which request it
holds. See the table in `daemon.endpoints` for the whole allocation."""


def encode(frame: Frame) -> bytes:
    """The tag, then the frame as JSON, as every request of the
    daemon's is."""
    return tagged(TAG, json(frame))


def decode(data: bytes) -> Frame:
    """The frame out of its payload: the tag checked, then the JSON."""
    tag, rest = split_tag(data)
    if tag != TAG:
        raise DecodeError("unexpected_tag", tag)
    return parse(Frame, rest)
