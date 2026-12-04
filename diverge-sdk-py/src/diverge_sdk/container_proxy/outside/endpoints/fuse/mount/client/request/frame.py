"""What a client's request frame carries for a FUSE mount."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.shared.containers.fuse.entry import Kind

from diverge_sdk.container_proxy.outside.endpoints import _tagged_json

__all__ = ["Frame", "encode", "decode"]


class Frame(Model):
    """Make one FUSE mount, as the container request named it: one
    `FuseMount` of the request, with which list it was on made explicit
    as the `kind`. The path is components from the container's root,
    never empty, no component empty or `.` or `..`.

    The id stays with the server. A `FuseMount` carries the caller's id
    for the mount, and this does not: the scope this opens IS the mount,
    every ask the mount makes rides it, and the server (which relays each
    ask to the caller as the provider protocol's own) knows the scope by
    the id and puts it back. A container cannot name a mount the caller
    did not make, because it never holds an id at all."""

    path: list[str]
    """Where the mount goes, as components from the container's root."""
    kind: Kind
    """One regular file, or a directory tree."""


_TAG = 2
"""This frame's tag among the scope-opening requests: see the table in
`outside.endpoints`."""


def encode(frame: Frame) -> bytes:
    """The tag, then the frame as JSON."""
    return _tagged_json.encode(_TAG, frame)


def decode(data: bytes) -> Frame:
    """The frame out of its payload, its tag checked."""
    return _tagged_json.decode(_TAG, Frame, data)
