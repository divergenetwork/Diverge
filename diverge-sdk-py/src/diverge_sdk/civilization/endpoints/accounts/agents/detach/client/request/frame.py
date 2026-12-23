"""What a client's request frame carries for an accounts agents detach."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

from diverge_sdk._model import Model, is_none
from diverge_sdk.civilization.endpoints.accounts.reference import Reference
from diverge_sdk.shared.mcp.attestation.account_agent import AccountAgent
from diverge_sdk.shared.relay import Relay
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Model):
    """Ask the civilization to detach a tool from an agent an account holds.

    The agent is the Rust's `agent`, an `AccountAgent`, flattened: its
    four members are this object's own, and `agent` reads them back as
    one."""

    account: Reference | None = Field(default=None, exclude_if=is_none)
    """The account that holds the agent, by identity. Absent, the account
    the request is served for. Naming another needs the grant over that
    account."""
    civilization_issuer: str
    """The agent's civilization, by the issuer of its identity: see
    `AccountAgent.civilization_issuer`. With the three after it, the Rust's
    flattened `agent`."""
    civilization_subject: str
    """The subject of that identity: see `AccountAgent.civilization_subject`."""
    template: str
    """The template the agent was made from on that civilization, by id: see
    `AccountAgent.template`."""
    index: Annotated[int, Field(ge=0, le=0xFFFF_FFFF_FFFF_FFFF)]
    """Its number among the agents that civilization made from that template:
    see `AccountAgent.index`."""
    tool: str
    """The tool, by its tool template's id: the tool of that template that
    is nobody's in particular."""
    relay: Relay | None = Field(default=None, exclude_if=is_none)
    """Served by another civilization: see `Relay`. Absent, served here."""

    @property
    def agent(self) -> AccountAgent:
        """The agent: the civilization it is of, its template and its index
        there, as one `AccountAgent`. The Rust's flattened member."""
        return AccountAgent(
            civilization_issuer=self.civilization_issuer,
            civilization_subject=self.civilization_subject,
            template=self.template,
            index=self.index,
        )


TAG = 193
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
