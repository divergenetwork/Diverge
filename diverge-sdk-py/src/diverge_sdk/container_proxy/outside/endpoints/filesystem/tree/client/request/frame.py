"""What a client's request frame carries for a tree."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.container_proxy.outside.endpoints import _tagged_json

__all__ = ["Frame", "encode", "decode"]


class Frame(Model):
    """Watch the container's tree, leaving these paths out.

    The server names the FUSE MOUNTS here: the ones it placed in the
    container that the caller serves itself, so that a watch of one
    would report the caller's own answers back to it, and every mount of
    a volume the provider watches itself and merges into the tree it
    sends the caller. Every other volume mount is not listed, and is in
    the tree. `/proc`, `/sys` and `/dev` are the proxy's own and are
    never listed. Each path is components from the container's root, the
    shape every path in this package takes; an empty one is dropped
    rather than read as the root. An ignored path does not exist as far
    as the stream is concerned: absent from the snapshot, never watched,
    an event under it dropped."""

    ignore: list[list[str]]
    """The paths to leave out, each as components from the root."""


_TAG = 3
"""This frame's tag among the scope-opening requests: see the table in
`outside.endpoints`."""


def encode(frame: Frame) -> bytes:
    """The tag, then the frame as JSON."""
    return _tagged_json.encode(_TAG, frame)


def decode(data: bytes) -> Frame:
    """The frame out of its payload, its tag checked."""
    return _tagged_json.decode(_TAG, Frame, data)
