"""What an image may call itself, and what a repository may be named."""

from __future__ import annotations

__all__ = ["NAME_BYTES", "named", "named_lowercase"]

NAME_BYTES = 128
"""The most bytes an image's name holds, and a repository's."""


def _alnum(character: str) -> bool:
    return character.isascii() and character.isalnum()


def named(name: str) -> bool:
    """Whether `name` may be an image's name. It is what one path
    component of an OCI repository name may be, but that its letters
    may be capitals. The rules:

    1. It is 1 to `NAME_BYTES` bytes long.
    2. It is runs of `a` to `z`, `A` to `Z` and `0` to `9`, joined by
       separators. No other byte is in it: no space, nothing that is
       not ASCII.
    3. A separator is `.`, `_`, `__`, or one or more `-`.
    4. It neither begins nor ends with a separator.

    `parse` holds every document's `name` to them. Case is kept and is
    told apart: `Agent` and `agent` are two names."""
    if not name or len(name.encode("utf-8")) > NAME_BYTES:
        return False
    if not _alnum(name[0]) or not _alnum(name[-1]):
        return False
    index = 0
    while index < len(name):
        if _alnum(name[index]):
            index += 1
            continue
        start = index
        while index < len(name) and not _alnum(name[index]):
            index += 1
        separator = name[start:index]
        if not (separator in (".", "_", "__") or all(character == "-" for character in separator)):
            return False
    return True


def named_lowercase(name: str) -> bool:
    """Whether `name` may be a registry's namespace or repository: one
    path component of an OCI repository name. It is an image's name by
    every rule of `named`, and one more:

    5. It has no capital: its letters are `a` to `z` alone, as OCI
       requires of a repository.

    So the two differ in case and in nothing else, and an image's name
    in lowercase is always a name a repository may have."""
    return named(name) and not any("A" <= character <= "Z" for character in name)
