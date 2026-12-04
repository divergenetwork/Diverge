"""What a client's request frame carries for an exec."""

from __future__ import annotations

from typing import TypeAlias

from diverge_sdk.container_proxy.outside.endpoints import _tagged_json
from diverge_sdk.shared.containers.exec.request.request import Request

__all__ = ["Frame", "encode", "decode"]

Frame: TypeAlias = Request
"""Run one command: the tag, then the command as JSON,
`shared.containers.exec`'s request."""

_TAG = 7
"""This frame's tag among the scope-opening requests: see the table in
`outside.endpoints`."""


def encode(frame: Frame) -> bytes:
    """The tag, then the command's JSON."""
    return _tagged_json.encode(_TAG, frame)


def decode(data: bytes) -> Frame:
    """The frame out of its payload, its tag checked."""
    return _tagged_json.decode(_TAG, Request, data)
