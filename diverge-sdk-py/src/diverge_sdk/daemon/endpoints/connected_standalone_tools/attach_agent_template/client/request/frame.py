"""What a client's request frame carries for an attach."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model, is_none
from diverge_sdk.daemon import reference
from diverge_sdk.shared.relay import Relay
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Model):
    """Ask the daemon to attach a connected tool to every agent of a
    template.

    The tool's name is the one its `create` gave it; the template is
    named by its id. Attaching is idempotent: a tool already attached to
    the template is attached to it after, and the daemon says so as it
    says it of a first attach. Every agent of the template — made
    already or made later, active or idle — has the tool from now on: a
    running one's proxy serves it from this instant and the agent is
    told its tool list changed."""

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


TAG = 155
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
