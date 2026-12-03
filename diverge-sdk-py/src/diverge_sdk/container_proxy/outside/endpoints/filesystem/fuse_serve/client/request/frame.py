"""What a client's request frame carries for a FUSE serve."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.container_proxy.outside.endpoints import _tagged_json

__all__ = ["Frame", "encode", "decode"]


class Frame(Model):
    """One directory of the container, served live.

    Nothing but the path: there is no mode, because a container has none,
    and nothing to leave out, because the proxy leaves out of a serve
    what it leaves out of every tree."""

    path: list[str]
    """The subtree, as path components from the container's root: the
    same meaning of "path" as everywhere else in this package, and the
    same frame of reference a `shared.filetree` stream uses. Empty is the
    root itself."""


_TAG = 6
"""This frame's tag among the scope-opening requests: see the table in
`outside.endpoints`."""


def encode(frame: Frame) -> bytes:
    """The tag, then the frame as JSON."""
    return _tagged_json.encode(_TAG, frame)


def decode(data: bytes) -> Frame:
    """The frame out of its payload, its tag checked."""
    return _tagged_json.decode(_TAG, Frame, data)
