"""What a client's request frame carries for a terminal."""

from __future__ import annotations

from typing import TypeAlias

from diverge_sdk.container_proxy.outside.endpoints import _tagged_json
from diverge_sdk.shared.containers.terminal.open import Open

__all__ = ["Frame", "encode", "decode"]

Frame: TypeAlias = Open
"""Open a terminal: the tag, then its size as JSON."""

_TAG = 8
"""This frame's tag among the scope-opening requests: see the table in
`outside.endpoints`."""


def encode(frame: Frame) -> bytes:
    """The tag, then the size's JSON."""
    return _tagged_json.encode(_TAG, frame)


def decode(data: bytes) -> Frame:
    """The frame out of its payload, its tag checked."""
    return _tagged_json.decode(_TAG, Open, data)
