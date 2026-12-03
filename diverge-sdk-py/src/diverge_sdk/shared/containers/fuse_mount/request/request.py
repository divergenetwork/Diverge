"""Where to mount, under what id, and which kind."""

from __future__ import annotations

from diverge_sdk._model import Model
from diverge_sdk.shared.containers.fuse.entry import Kind
from diverge_sdk.wire.decode import parse
from diverge_sdk.wire.encode import json

__all__ = ["Request", "encode", "decode"]


class Request(Model):
    """Serve one more file or directory into the running container.

    Opened on the run's scope at any time after the id. The mount is
    what a `FuseMount` of the run's request is (the same path rules,
    the same asks under the same id) with the kind said here, since
    there is no list to put it on."""

    container_path: list[str]
    """Where the mount appears inside the container, as path components
    from its root: not the root, no component empty, `.` or `..`, and
    no mount's the container holds, inside none and holding none."""
    id: str
    """The caller's own id for the mount, echoed back on every ask the
    provider sends for it: not one the container holds a FUSE mount
    under."""
    kind: Kind
    """One file, or a tree. See `Kind`."""


def encode(request: Request) -> bytes:
    """Its JSON, and nothing in front of it."""
    return json(request)


def decode(data: bytes) -> Request:
    """The request out of its JSON."""
    return parse(Request, data)
