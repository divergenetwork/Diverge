"""What both ends sign, and draw their keys under."""

from __future__ import annotations

import hashlib
import struct
from typing import Literal

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import mldsa
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from ..frame.auth import PUBLIC_KEY_LEN, SIGNATURE_LEN
from ..seal import KEY_LEN, Seal
from .exchange import Shared

__all__ = ["Role", "transcript", "signed", "proven", "verify", "seals"]

_LABEL = b"diverge handshake"
_CONNECTOR = b"diverge connector"
_CONNECTEE = b"diverge connectee"

Role = Literal["connector", "connectee"]
"""Which end signs: the connector's byte is `0`, the connectee's `1`."""


def transcript(
    connector_exchange: bytes,
    encapsulation: bytes,
    connectee_exchange: bytes,
    ciphertext: bytes,
    connector_token: str,
    connectee_token: str,
) -> bytes:
    """The handshake's transcript: the ASCII `diverge handshake`; the
    connector's one-time X25519 key and its encapsulation key; the
    connectee's one-time X25519 key and its ciphertext; the connector's
    token behind its length, a `u32`, big-endian; and the connectee's
    token behind its length, the same way. The identity keys are not in
    it: each token names its own, by thumbprint."""
    ours, theirs = connector_token.encode("utf-8"), connectee_token.encode("utf-8")
    return b"".join(
        (
            _LABEL,
            connector_exchange,
            encapsulation,
            connectee_exchange,
            ciphertext,
            struct.pack(">I", len(ours)),
            ours,
            struct.pack(">I", len(theirs)),
            theirs,
        )
    )


def signed(said: bytes, role: Role) -> bytes:
    """What `role` signs: the transcript, then its byte."""
    return said + (b"\x00" if role == "connector" else b"\x01")


def proven(said: bytes, role: Role, key: bytes, signature: bytes) -> bool:
    """Whether `signature` is `role`'s over the transcript `said`, by the
    ML-DSA-87 public key `key`: FIPS 204 Algorithm 3, `ML-DSA.Verify`,
    with the empty context. The rules:

    1. A signature whose encoding FIPS 204 Algorithm 27 rejects -- a
       malformed hint, or a response out of its bound -- is no
       signature.
    2. Any other is checked against the key, whose every encoding of
       `PUBLIC_KEY_LEN` bytes is a key."""
    return verify(key, signed(said, role), signature)


def verify(key: bytes, message: bytes, signature: bytes) -> bool:
    """Whether `signature` is the ML-DSA-87 signature of `message` by the
    public key `key`, pure, with the empty context: FIPS 204 Algorithm
    3. The one check every ML-DSA-87 signature here is held to -- a
    handshake's, and a token's. A key or a signature of another length
    is none."""
    if len(key) != PUBLIC_KEY_LEN or len(signature) != SIGNATURE_LEN:
        return False
    try:
        mldsa.MLDSA87PublicKey.from_public_bytes(key).verify(signature, message)
        return True
    except (InvalidSignature, ValueError):
        return False


def seals(said: bytes, shared: Shared) -> tuple[Seal, Seal]:
    """The two directions the `shared` input key makes under the
    transcript `said`, `(connector, connectee)`: HKDF-SHA-384, the salt
    the SHA-384 of the transcript, the input key the joined shared
    secret, and thirty-two bytes under each of two infos: `diverge
    connector`, the key of what the connector sends, and `diverge
    connectee`, the key of what the connectee sends."""
    salt = hashlib.sha384(said).digest()

    def drawn(info: bytes) -> Seal:
        return Seal(HKDF(algorithm=hashes.SHA384(), length=KEY_LEN, salt=salt, info=info).derive(shared.bytes()))

    return drawn(_CONNECTOR), drawn(_CONNECTEE)
