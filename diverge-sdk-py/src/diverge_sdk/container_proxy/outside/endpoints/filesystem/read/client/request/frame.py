"""What a client's request frame carries for a read."""

from __future__ import annotations

from typing import TypeAlias

from diverge_sdk.container_proxy.outside.endpoints import _tagged_json
from diverge_sdk.shared.containers.read.request.request import Request

__all__ = ["Frame", "encode", "decode"]

Frame: TypeAlias = Request
"""One file, read out of the container: the `read.request.Request` the
caller sent the provider, carried the last hop: the path, as components
from the container's root. See `shared.containers.read` for why this is
one file and never a directory."""

_TAG = 4
"""This frame's tag among the scope-opening requests: see the table in
`outside.endpoints`."""


def encode(frame: Frame) -> bytes:
    """The tag, then the request's own JSON."""
    return _tagged_json.encode(_TAG, frame)


def decode(data: bytes) -> Frame:
    """The frame out of its payload, its tag checked."""
    return _tagged_json.decode(_TAG, Request, data)
