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
    """Ask the daemon to attach a connected tool to one agent.

    A name is the one its create gave it — the tool's `create` among the
    daemon's standalone and connected tools together, the agent's among
    the caller's agents — compared as the daemon compares names and not
    read. Attaching is idempotent: a tool already attached to the agent
    is attached to it after, and the daemon says so as it says it of a
    first attach. The agent may be active: the tool is among the servers
    the daemon answers its tool calls with from now on, the agent is
    told its tool list changed, and the other daemon's connect is opened
    at the agent's next use of it."""

    tool: reference.ConnectedStandaloneTool
    """The connected tool: by its name, as its create gave it, or by the
    daemon it is on, the tool as that daemon names it, and its index,
    which name it once and for all. See
    `reference.ConnectedStandaloneTool`."""

    agent: reference.Agent
    """The agent: by its name, as its create gave it, or by its template
    and its index, which name it once and for all. See
    `reference.Agent`."""

    relay: Relay | None = Field(default=None, exclude_if=is_none)
    """Served by another daemon: see `Relay`. Absent, served here."""


TAG = 153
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
