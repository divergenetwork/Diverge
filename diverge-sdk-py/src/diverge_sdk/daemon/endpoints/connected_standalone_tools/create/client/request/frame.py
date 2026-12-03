"""What a client's request frame carries for a create."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model, is_empty, is_none
from diverge_sdk.daemon.endpoints.daemons.id import DaemonId
from diverge_sdk.daemon.reference.remote_tool import RemoteTool
from diverge_sdk.shared.relay import Relay
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Model):
    """Ask the daemon to hold, under a name, a tool another daemon holds.

    Three things name the tool: the daemon it is on, by a record of
    `daemons` (and so the account on it this daemon reaches the tool
    as), the route beyond it, and the tool as that daemon names it; and
    the name it is held under here from then on. Nothing here is what the
    container is made from: that is the other daemon's, and an `edit` of
    a connected tool changes its name alone.

    Nothing is connected now: the daemon records the tool and answers. A
    daemon that cannot be reached, or a tool it does not have or does not
    allow, is not this request's error: it is the tool not deployed in a
    `list`, and the agent's tool calls failing.

    The name is optional: unique across the daemon's standalone and
    connected tools together, one namespace for both families beside the
    agents'. The daemon refuses a request whose name is a standalone or a
    connected tool's already, with `in_use`; a request with no name is
    never refused for one, the tool being reached by the daemon, the tool
    it is held from and its index."""

    daemon: DaemonId
    """The daemon the tool is on, by the ID of this daemon's record of it,
    and so the account of ours it is reached as: see `daemons`. An ID no
    record has is the create's error. The caller must hold the daemons
    grant's `relay` over it."""
    route: list[DaemonId] = Field(default_factory=list[DaemonId], exclude_if=is_empty)
    """The remote-daemon records the tool's connect is relayed through
    beyond `daemon`, each by its ID on the daemon before it: the tool is
    on the last. Empty, the default, the tool is on `daemon`."""
    tool: RemoteTool
    """The tool, as that daemon names it once and for all: by its
    template and its index there, never by its name there. See
    `reference.RemoteTool`. Compared by this daemon, and read by that
    one."""
    name: str | None = Field(default=None, exclude_if=is_none)
    """The name, if any, unique across the daemon's standalone and
    connected tools together. Absent, the tool has none, and is reached
    by the daemon, the tool and its index only."""
    relay: Relay | None = Field(default=None, exclude_if=is_none)
    """Served by another daemon: see `Relay`. Absent, served here."""


TAG = 146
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
