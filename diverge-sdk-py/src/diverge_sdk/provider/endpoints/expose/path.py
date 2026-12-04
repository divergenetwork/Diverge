"""The path of an exposure: the last part of its URL."""

from __future__ import annotations

__all__ = ["valid"]


def valid(path: str) -> bool:
    """Whether `path` is one an exposure may have. The rules:

    1. It is not empty.
    2. Every character of it is an ASCII letter, an ASCII digit, `-`,
       `.`, `_` or `~`. It therefore holds no `/`, and is exactly one
       segment of a URL's path, written as it is with nothing escaped.
    3. It is neither `.` nor `..`.

    A `run` whose path is not valid is answered `{"kind":"invalid"}`,
    and nothing is exposed."""
    # Rule 1.
    if not path:
        return False
    # Rule 2.
    if not all(character.isascii() and (character.isalnum() or character in "-._~") for character in path):
        return False
    # Rule 3.
    return path not in (".", "..")
