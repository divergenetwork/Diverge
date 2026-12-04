"""A name, as a folder's or a file's."""

from __future__ import annotations

import re
from urllib.parse import quote

__all__: list[str] = []

_DEVICES = frozenset(
    ["CON", "PRN", "AUX", "NUL"] + [f"COM{n}" for n in range(1, 10)] + [f"LPT{n}" for n in range(1, 10)]
)
"""The names Windows reserves for devices, whatever follows them after
a dot and in any case."""

_ESCAPE = re.compile(rb"%([0-9A-Fa-f]{2})")


def encode(name: str) -> str:
    """`name` as a folder or a file may be named on every platform, and
    read back by `decode`, byte for byte as the Rust encodes it:

    1. Every byte of its UTF-8 but `A-Z a-z 0-9 - . _ ~` is `%XX`, the
       hex uppercase.
    2. A name that would then be `.` or `..`, or begin with a Windows
       device name -- before a dot or alone, in any case -- has its
       first character encoded too.
    3. A trailing `.`, which Windows drops from a name, is encoded.
    """
    # `quote` with nothing safe leaves exactly the unreserved bytes.
    encoded = quote(name.encode("utf-8"), safe="")
    stem = encoded.split(".")[0]
    if encoded in (".", "..") or stem.upper() in _DEVICES:
        encoded = f"%{ord(encoded[0]):02X}{encoded[1:]}"
    if encoded.endswith("."):
        encoded = encoded[:-1] + "%2E"
    return encoded


def decode(encoded: str) -> str | None:
    """The name `encoded` was made from, or `None` when it is not one
    `encode` made: escapes that are not UTF-8. A `%` not followed by
    two hex digits is kept as it is, as the Rust's decoding keeps
    it."""
    data = _ESCAPE.sub(lambda match: bytes([int(match.group(1), 16)]), encoded.encode("utf-8", "surrogatepass"))
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None
