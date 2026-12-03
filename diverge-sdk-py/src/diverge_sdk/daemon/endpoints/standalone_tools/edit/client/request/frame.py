"""What a client's request frame carries for an edit."""

from __future__ import annotations

from pydantic import Field

from diverge_sdk._model import Model, is_none
from diverge_sdk.daemon.patch.operation import Patch
from diverge_sdk.daemon import reference
from diverge_sdk.shared.relay import Relay
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Model):
    """Ask the daemon to change a tool: a patch to its editable members, its
    name, its own provider, its own mounts and what of it is exposed.

    The tool is named by its name, or by its template and its index, as
    `daemon.reference` states. The patch is applied to the tool's
    `Editable` document, whole or not at all, and the result is the tool
    from then on. A tool whose container is running takes one kind of
    change to its mounts: FUSE mounts appended to either list, each
    mounted into the running container before the edit persists; a
    result differing in anything else of the run is answered `active`,
    and nothing changed. What the tool's template says is not edited: it
    is the tool's for its life."""

    tool: reference.Tool
    """The tool: by its name, as its create gave it, or by what names it
    once and for all. See `reference.Tool`."""
    patch: Patch
    """The patch: see `Patch`, and `Editable` for the document it is
    applied to. Empty, nothing changes."""
    relay: Relay | None = Field(default=None, exclude_if=is_none)
    """Served by another daemon: see `Relay`. Absent, served here."""


TAG = 17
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
