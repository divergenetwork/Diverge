"""The 32 bytes of the proof."""

from __future__ import annotations

from diverge_sdk.wire.decode import DecodeError

__all__ = ["Frame", "encode", "decode"]

Frame = bytes
"""The proof, verbatim: exactly 32 bytes, no header, no tag:
`SHA-256(nonce || D)`. At most one per channel, then the finish."""

_LENGTH = 32


def encode(frame: Frame) -> bytes:
    """The 32 bytes, as they are; a proof of any other length is no
    proof, and is refused with `ValueError`."""
    if len(frame) != _LENGTH:
        raise ValueError(f"a proof is {_LENGTH} bytes, and this one is {len(frame)}")
    return bytes(frame)


def decode(data: bytes) -> Frame:
    """The 32 bytes; a payload of any other length is the `body` error."""
    if len(data) != _LENGTH:
        raise DecodeError("body")
    return bytes(data)
