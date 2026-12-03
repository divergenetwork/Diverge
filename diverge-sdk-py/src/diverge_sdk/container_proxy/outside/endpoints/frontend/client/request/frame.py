"""What a client's request frame carries for a frontend request."""

from __future__ import annotations

from typing import TypeAlias

from diverge_sdk.container_proxy.outside.endpoints import _tagged_json
from diverge_sdk.shared.containers.frontend.request import Head

__all__ = ["Frame", "encode", "decode"]

Frame: TypeAlias = Head
"""Open a frontend request: the tag, then its head as JSON."""

_TAG = 9
"""This frame's tag among the scope-opening requests: see the table in
`outside.endpoints`."""


def encode(frame: Frame) -> bytes:
    """The tag, then the head's JSON."""
    return _tagged_json.encode(_TAG, frame)


def decode(data: bytes) -> Frame:
    """The frame out of its payload, its tag checked."""
    return _tagged_json.decode(_TAG, Head, data)
