"""What a client's request frame carries for a create."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import is_empty, is_none
from diverge_sdk.daemon.create.inner import Inner
from diverge_sdk.daemon.expose.expose import Expose
from diverge_sdk.shared.relay import Relay
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Inner):
    """Ask the daemon to create a tool under a name, from a template.

    What every tool made from the template shares (the image, the limits,
    the arguments, and a provider and mounts where the template names
    them) is the `template`, named by its id; what is this tool's own is
    here: a provider where the template names none, mounts beside the
    template's, what of it is exposed beside the template's, and the name
    the tool is held under from then on. The `Inner` is flattened in, the
    agents create's shape, because a tool container is made of what an
    agent container is made of; what makes it a tool is the image, which
    runs an MCP server, and what the daemon does with it. What the tool
    may ask of the daemon is not here: its container declares it at its
    registration, every time it starts.

    The name is optional: unique across the daemon's standalone and
    connected tools together, one namespace for both families beside the
    agents'. The daemon refuses a request whose name is a standalone or a
    connected tool's already, with `in_use`; a request with no name is
    never refused for one. The daemon compares the name and does not
    read it."""

    expose: list[Expose] = Field(default_factory=list[Expose], exclude_if=is_empty)
    """What of this tool is reached at a public URL beside what its
    template exposes: see `daemon.expose`. The tool's own, added after the
    template's and in place of none of it; an edit changes it. Absent
    when empty."""
    name: str | None = Field(default=None, exclude_if=is_none)
    """The name, if any, unique across the daemon's standalone and
    connected tools together, by which the tool is reached afterwards
    beside its template and its index. Absent, the tool has none."""
    relay: Relay | None = Field(default=None, exclude_if=is_none)
    """Served by another daemon: see `Relay`. Absent, served here."""


TAG = 15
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
