"""A key's thumbprint."""

from __future__ import annotations

import base64
import hashlib

__all__ = ["thumbprint"]


def _base64url(data: bytes) -> str:
    """`data` as unpadded base64url."""
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def thumbprint(key: bytes) -> bytes:
    """The RFC 7638 SHA-256 thumbprint of the P-256 public key `key`, an
    uncompressed point: the SHA-256 of the key as a JSON Web Key with its
    required members alone, in lexicographic order and with nothing
    between them,

        {"crv":"P-256","kty":"EC","x":"<x>","y":"<y>"}

    `x` and `y` the 32 bytes of each coordinate as unpadded base64url.
    It is what a token bound to the key carries as `cnf.jkt`, RFC 9449
    6.1; an end computes it over the key the other end sent and holds it
    against the one the other end's token names."""
    canonical = f'{{"crv":"P-256","kty":"EC","x":"{_base64url(key[1:33])}","y":"{_base64url(key[33:65])}"}}'
    return hashlib.sha256(canonical.encode("ascii")).digest()
