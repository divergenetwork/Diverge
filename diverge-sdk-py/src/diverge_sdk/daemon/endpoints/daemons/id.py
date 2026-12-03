"""A remote daemon's record, by what it reaches and as whom."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import AfterValidator

__all__ = ["DaemonId", "DaemonIdError", "DaemonIdErrorKind", "parse"]

_ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
_DIGITS = 11
"""The most digits a 64-bit value takes in base62."""

DaemonIdErrorKind = Literal["empty", "long", "digit", "leading_zero", "overflow"]


class DaemonIdError(ValueError):
    """A string that is no daemon ID: no characters; more than eleven;
    a character that is no base62 digit; a leading zero on a value that
    is not zero, which is not the shortest form; or a value above the
    largest 64-bit one."""

    kind: DaemonIdErrorKind

    def __init__(self, kind: DaemonIdErrorKind) -> None:
        super().__init__(
            {
                "empty": "a daemon id is empty",
                "long": f"a daemon id is more than {_DIGITS} characters",
                "digit": "a daemon id holds a character that is not 0-9, A-Z or a-z",
                "leading_zero": "a daemon id has a leading zero",
                "overflow": "a daemon id is above the largest 64-bit value",
            }[kind]
        )
        self.kind = kind


def parse(text: str) -> int:
    """The 64-bit value `text` spells, read as the Rust's `FromStr`
    reads it and in its order; anything else is the `DaemonIdError`."""
    if not text:
        raise DaemonIdError("empty")
    if len(text) > _DIGITS:
        raise DaemonIdError("long")
    if len(text) > 1 and text[0] == "0":
        raise DaemonIdError("leading_zero")
    value = 0
    for character in text:
        digit = _ALPHABET.find(character)
        if digit < 0:
            raise DaemonIdError("digit")
        value = value * 62 + digit
    if value >> 64:
        raise DaemonIdError("overflow")
    return value


def _checked(text: str) -> str:
    parse(text)
    return text


DaemonId = Annotated[str, AfterValidator(_checked)]
"""A remote daemon's record, by the hash of what it reaches and as
whom: the one way every relay, every connected tool, every key,
reference and attestation, and every list filter and grant names a
record. On the wire a base62 string, `0-9A-Za-z`, the shortest form,
one to eleven characters, of a 64-bit value: the first eight bytes,
big-endian, of the SHA-256 of the record's `daemon`, `identity`,
`providers`, `ips` and `addresses`. The daemon computes it and answers
it on an add; this SDK carries it."""
