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
    """Ask the daemon to detach a connected tool from one agent.

    A name is the one its create gave it — the tool's `create`, the
    agent's — compared as the daemon compares names and not read.
    Detaching is idempotent: a tool not attached to the agent is not
    attached to it after, and the daemon says so as it says it of a
    detach that took a tool off. The agent may be active: the tool
    leaves the servers the daemon answers its tool calls with at that
    instant, the agent is told its tool list changed, and a call in
    flight to the tool is answered still. The other daemon's connect is
    let go `idle_seconds` after the tool's last use, whoever used it."""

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


TAG = 154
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
