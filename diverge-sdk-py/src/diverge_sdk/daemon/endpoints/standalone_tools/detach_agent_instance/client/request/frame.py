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
    """Ask the daemon to detach a tool from one agent, by their names.

    Each name is the one its `create` gave it, compared as the daemon
    compares names and not read. Detaching is idempotent: a tool not
    attached to the agent is not attached to it after, and the daemon
    says so as it says it of a detach that took a tool off. The agent
    may be active: the tool leaves the servers the daemon answers its
    tool calls with at that instant, the agent is told its tool list
    changed, and a call in flight to the tool is answered still. A lazy
    tool's container is stopped `idle_seconds` after its last use,
    whoever used it; an eager tool's runs on while anything is attached
    to it."""

    tool: reference.Tool
    """The tool: by its name, as its create gave it, or by its template
    and its index, which name it once and for all. See `reference.Tool`."""

    agent: reference.Agent
    """The agent: by its name, as its create gave it, or by its template
    and its index, which name it once and for all. See
    `reference.Agent`."""

    relay: Relay | None = Field(default=None, exclude_if=is_none)
    """Served by another daemon: see `Relay`. Absent, served here."""


TAG = 20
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
