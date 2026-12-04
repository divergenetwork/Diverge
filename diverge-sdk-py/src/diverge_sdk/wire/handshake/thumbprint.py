"""A key's thumbprint."""

from __future__ import annotations

import base64
import hashlib

__all__ = ["thumbprint"]


def _base64url(data: bytes) -> str:
    """`data` as unpadded base64url."""
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def thumbprint(key: bytes) -> bytes:
    """The RFC 7638 SHA-256 thumbprint of the ML-DSA-87 public key `key`:
    the SHA-256 of the key as a JSON Web Key of RFC 9964 with its
    required members alone, in lexicographic order and with nothing
    between them,

        {"alg":"ML-DSA-87","kty":"AKP","pub":"<pub>"}

    `pub` the key's 2592 bytes as unpadded base64url. It is what a token
    bound to the key carries as `cnf.jkt`, there as unpadded base64url,
    RFC 9449 6.1; an end computes it over the key the other end sent and
    holds it against the one the other end's token names."""
    canonical = f'{{"alg":"ML-DSA-87","kty":"AKP","pub":"{_base64url(key)}"}}'
    return hashlib.sha256(canonical.encode("ascii")).digest()
