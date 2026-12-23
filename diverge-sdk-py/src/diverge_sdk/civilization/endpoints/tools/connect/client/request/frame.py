"""What a client's request frame carries for a connect."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model, is_none
from diverge_sdk.shared.mcp.attestation.account_agent import AccountAgent
from diverge_sdk.shared.relay import Relay
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Model):
    """Ask the civilization to serve a tool to an agent the account holds there:
    start its container if it does not run, and answer the tool's MCP
    exchanges on this scope. The scope keeps no lazy tool running: a
    hold asked for on it does. The tool is named by its template alone:
    the one of that template that is nobody's in particular."""

    template: str
    """The tool template the tool was made from, by id."""
    agent: AccountAgent
    """The agent this connect is for: one the account holds on this
    civilization, by its four members (see `AccountAgent` and
    `civilization.endpoints.accounts.agents`) with this tool attached. The
    account's own: no member names another account. The tool is told it
    on every call, and may ask that agent something over this
    connect."""
    relay: Relay | None = Field(default=None, exclude_if=is_none)
    """Served by another civilization: see `Relay`. Absent, served here."""


TAG = 81
"""This frame's tag among the scope-opening requests: one byte at the
front of the payload, which is what tells a reader which request it
holds. See the table in `civilization.endpoints` for the whole allocation."""


def encode(frame: Frame) -> bytes:
    """The tag, then the frame as JSON."""
    return tagged(TAG, json(frame))


def decode(data: bytes) -> Frame:
    """The frame out of its payload: the tag checked, then the JSON."""
    tag, rest = split_tag(data)
    if tag != TAG:
        raise DecodeError("unexpected_tag", tag)
    return parse(Frame, rest)
