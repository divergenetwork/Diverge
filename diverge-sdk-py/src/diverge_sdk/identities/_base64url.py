"""base64url, as JWTs and JSON Web Keys write it."""

from __future__ import annotations

import base64
import re

__all__: list[str] = []

_BARE = re.compile(r"[A-Za-z0-9_-]*")
_PADDED = re.compile(r"[A-Za-z0-9_-]*={0,2}")


def encode(data: bytes) -> str:
    """`data` as unpadded base64url."""
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def decode(text: str, padding: bool) -> bytes | None:
    """The bytes `text` is as base64url, or `None` where it is not:
    `padding` says whether a trailing `=` is let pass, as JWT's readers
    let it, or refused, as a key file's reader refuses it. Trailing
    bits that are not zero are refused, as the Rust's reader refuses
    them: one text, one value."""
    if not (_PADDED if padding else _BARE).fullmatch(text):
        return None
    bare = text.rstrip("=")
    if len(bare) % 4 == 1:
        return None
    data = base64.urlsafe_b64decode(bare + "=" * (-len(bare) % 4))
    if encode(data) != bare:
        return None
    return data
