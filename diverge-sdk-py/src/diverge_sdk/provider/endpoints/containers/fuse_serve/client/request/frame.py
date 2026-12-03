"""What a client's request frame carries for a container FUSE serve."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.wire.decode import DecodeError, parse, split_tag
from diverge_sdk.wire.encode import json, tagged

__all__ = ["Frame", "TAG", "encode", "decode"]


class Frame(Model):
    """Serve a subtree of a running container: answer the FUSE asks the
    caller opens on the scope from the container's own filesystem.

    # An id, and the same access model as a connect

    The id is the one the container's run answered with, a capability
    the provider minted and nobody can guess. A caller names only a
    container it is running: an id under which nothing runs, and an id
    whose runner the caller is not, are refused alike, so a caller
    cannot learn from the answer whether an id it holds is somebody
    else's.

    # A path, as components

    The subtree is named as path components from the container's root:
    the same meaning of "path" as everywhere else in this package, and
    the frame of reference a `shared.filetree` stream uses. Empty is the
    root itself. Each component is a name: not empty, not `.` or `..`,
    holding no `/` and no NUL. A path that is not a directory of the
    container, or that lies under `/proc`, `/sys` or `/dev`, is the FUSE
    serve refused."""

    id: str
    """Which container, by the id its run answered with."""
    path: list[str]
    """The subtree, as components from the container's root; empty for
    the root."""


TAG = 2
"""This frame's tag among the scope-opening requests: one byte at the
front of the payload, which is what tells a reader which request it
holds. See the table in `provider.endpoints` for the whole allocation."""


def encode(frame: Frame) -> bytes:
    """The tag, then the frame as JSON, like every other container
    request."""
    return tagged(TAG, json(frame))


def decode(data: bytes) -> Frame:
    """The frame out of its payload: the tag checked, then the JSON."""
    tag, rest = split_tag(data)
    if tag != TAG:
        raise DecodeError("unexpected_tag", tag)
    return parse(Frame, rest)
