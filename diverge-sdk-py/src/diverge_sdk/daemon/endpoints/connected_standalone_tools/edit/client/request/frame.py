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
    """Ask the daemon to change a connected tool: a patch to its editable
    members, its name.

    The tool is named by its name, or by the daemon it is on, the tool as
    that daemon names it, and its index, as `daemon.reference` states.
    The patch is applied to the tool's `Editable` document, whole or not
    at all, and the result is the tool from then on. A connect held on
    the tool is not touched: an agent's calls in flight are answered
    still, and the tool is reached by its new name at once."""

    tool: reference.ConnectedStandaloneTool
    """The connected tool: by its name, as its create gave it, or by what names it
    once and for all. See `reference.ConnectedStandaloneTool`."""
    patch: Patch
    """The patch: see `Patch`, and `Editable` for the document it is
    applied to. Empty, nothing changes."""
    relay: Relay | None = Field(default=None, exclude_if=is_none)
    """Served by another daemon: see `Relay`. Absent, served here."""


TAG = 149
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
