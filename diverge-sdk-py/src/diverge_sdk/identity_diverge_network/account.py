"""Which account."""

from __future__ import annotations

import re
from dataclasses import dataclass

__all__ = ["Account"]

_USABLE = re.compile(r"[A-Za-z0-9_-]{1,255}")


@dataclass(frozen=True, order=True)
class Account:
    """An account: one user of one issuer, written `<issuer>.<id>`. At
    `identity.diverge.network` it sets a username, once, and every
    subject that begins with that username is the account's own.
    Ordered by issuer, then id, as the Rust's derived `Ord` orders
    it."""

    issuer: str
    """The issuer's name."""
    id: str
    """The user's id at the issuer: the one it never changes, as text."""

    def __str__(self) -> str:
        """As the Rust's `Display` writes it, and as its files are named:
        `<issuer>.<id>`."""
        return f"{self.issuer}.{self.id}"


def usable(id: str) -> bool:
    """Whether `id` may be an account's: from one to 255 ASCII letters,
    digits, `-` and `_`. Every issuer's is -- GitHub's and Google's are
    digits -- and a file is named by it as it is, so one that is not is
    refused, and names nothing."""
    return _USABLE.fullmatch(id) is not None
