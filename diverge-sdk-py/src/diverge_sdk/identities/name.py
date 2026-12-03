"""Which identity, and where it is."""

from __future__ import annotations

import os
from dataclasses import dataclass

from ._encode import encode

__all__ = ["Name"]


@dataclass(frozen=True, order=True)
class Name:
    """An identity: one subject at one issuer. Ordered by issuer, then
    subject, as the Rust's derived `Ord` orders it."""

    issuer: str
    """The issuer identifier, exactly as its discovery document gives
    it: every token's `iss`."""
    subject: str
    """The subject: every token's `sub`."""

    def __str__(self) -> str:
        """As the Rust's `Display` writes it: `` `subject` at `issuer` ``."""
        return f"`{self.subject}` at `{self.issuer}`"


@dataclass(frozen=True)
class Paths:
    """The files of one identity."""

    folder: str
    """The issuer's folder."""
    record: str
    """The identity: `<subject>.json`."""
    lock: str
    """Its lock: `<subject>.lock`."""
    staging: str
    """Where a write is staged before it is renamed over the record:
    `.<subject>.json.writing`."""
    key: str
    """The identity's key on this host: `<subject>.key`."""
    key_staging: str
    """Where the key is staged before it is renamed over the key:
    `.<subject>.key.writing`."""


def paths(folder: str, name: Name) -> Paths:
    """The files of `name`, under the identities' folder `folder`."""
    issuer = os.path.join(folder, encode(name.issuer))
    subject = encode(name.subject)
    return Paths(
        folder=issuer,
        record=os.path.join(issuer, f"{subject}.json"),
        lock=os.path.join(issuer, f"{subject}.lock"),
        staging=os.path.join(issuer, f".{subject}.json.writing"),
        key=os.path.join(issuer, f"{subject}.key"),
        key_staging=os.path.join(issuer, f".{subject}.key.writing"),
    )
