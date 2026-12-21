"""What a client's request frame carries for a connect."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model, is_none
from diverge_sdk.shared.mcp.attestation.connected import ConnectedAgent
from diverge_sdk.shared.relay import Relay
from diverge_sdk.shared.via import Via
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Model):
    """Ask the daemon to serve a tool: start its container if it does not
    run, and answer the tool's MCP exchanges on this scope. The scope
    keeps no lazy tool running: a hold asked for on it does. The
    tool is named by its template alone: the one of that template that
    is nobody's in particular."""

    template: str
    """The tool template the tool was made from, by id."""
    agent: ConnectedAgent | None = Field(default=None, exclude_if=is_none)
    """The agent of the caller's this connect is held for, by its
    template and its index on the caller's own daemon: what a daemon
    states when it opens a connect for one of its agents. The tool is
    told it, as the account's word, on every call (see `ConnectedAgent`)
    and may ask that agent something over this connect. Absent for a
    connect made for no agent, which is asked nothing. Only an account's
    connect states one."""
    relay: Relay | None = Field(default=None, exclude_if=is_none)
    """Served by another daemon: see `Relay`. Absent, served here."""
    via: Via | None = Field(default=None, exclude_if=is_none)
    """Asked for others: see `Via`. Absent, the account asks for itself."""


TAG = 81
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
