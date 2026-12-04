"""What a client's request frame carries for a write."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.container_proxy.outside.endpoints import _tagged_json

__all__ = ["Frame", "encode", "decode"]


class Frame(Model):
    """One file, written into the container.

    No length and no mode: the content travels on the channel the proxy
    opens (see `filesystem.write` for why it goes that direction) and
    what the file looks like on disk is the container's business."""

    path: list[str]
    """The destination, as path components from the container's root:
    the same meaning of "path" as everywhere else in this package, and the
    same frame of reference a `shared.filetree` stream uses. Components
    rather than a joined string: a path is a sequence, and joining it
    would invent a separator that then has to be escaped out of names
    containing it."""


_TAG = 5
"""This frame's tag among the scope-opening requests: see the table in
`outside.endpoints`."""


def encode(frame: Frame) -> bytes:
    """The tag, then the frame as JSON."""
    return _tagged_json.encode(_TAG, frame)


def decode(data: bytes) -> Frame:
    """The frame out of its payload, its tag checked."""
    return _tagged_json.decode(_TAG, Frame, data)
