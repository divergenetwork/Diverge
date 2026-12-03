"""A token, verified."""

from __future__ import annotations

from dataclasses import dataclass

__all__ = ["Verified"]


@dataclass(frozen=True)
class Verified:
    """Who a verified token names, by what key, and until when."""

    issuer: str
    """Its `iss`."""
    subject: str
    """Its `sub`."""
    expires: int
    """Its `exp`, in seconds since the Unix epoch."""
    thumbprint: bytes
    """The thumbprint of the key it is bound to, its `cnf.jkt`:
    thirty-two bytes, what its presenter's key is held to."""
