"""Bytes as JSON: standard base64, padded.

What every JSON form of the package's that carries raw bytes writes
them as (a command's output, a message's body). A model's member that
does is typed `Base64`, which writes and reads it so.
"""

from __future__ import annotations

import base64 as _base64
import binascii
from typing import Annotated, Any

from pydantic import PlainSerializer, PlainValidator, ValidationInfo

__all__ = ["serialize", "deserialize", "Base64"]


def serialize(data: bytes) -> str:
    """The bytes as one string of standard base64, padded."""
    return _base64.b64encode(data).decode("ascii")


def deserialize(text: str) -> bytes:
    """One string of standard base64, padded, as the bytes it says. A
    string that is not (a length that is not a multiple of four, a
    character outside the alphabet, padding anywhere but the end, or
    trailing bits that are not zero) raises `ValueError`, as the Rust
    refuses to deserialize it."""
    try:
        out = binascii.a2b_base64(text.encode("ascii"), strict_mode=True)
    except (binascii.Error, UnicodeEncodeError) as cause:
        raise ValueError(f"not base64: {cause}") from cause
    if serialize(out) != text:
        raise ValueError("base64 has trailing bits that are not zero")
    return out


def _validate(value: Any, info: ValidationInfo) -> bytes:
    if isinstance(value, str):
        return deserialize(value)
    if isinstance(value, (bytes, bytearray, memoryview)) and info.mode == "python":
        return bytes(value)  # type: ignore[arg-type]
    raise ValueError("bytes are a string of standard base64")


Base64 = Annotated[bytes, PlainValidator(_validate), PlainSerializer(serialize, return_type=str)]
"""Bytes, written as one string of standard base64, padded: the
member serde writes with this module's `serialize` and reads with its
`deserialize`. Built from Python with `bytes`; read from JSON only as
base64 text."""
