"""What both ends sign, and draw their keys under."""

from __future__ import annotations

import hashlib
import struct
from typing import Literal

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from ..frame.auth import POINT_LEN, SIGNATURE_LEN
from ..seal import KEY_LEN, Seal

__all__ = ["Role", "transcript", "signed", "proven", "seals"]

_LABEL = b"diverge handshake"
_CONNECTOR = b"diverge connector"
_CONNECTEE = b"diverge connectee"

Role = Literal["connector", "connectee"]
"""Which end signs: the connector's byte is `0`, the connectee's `1`."""


def transcript(connector_key: bytes, connectee_key: bytes, connector_token: str, connectee_token: str) -> bytes:
    """The handshake's transcript: the ASCII `diverge handshake`; the
    connector's one-time key; the connectee's one-time key; the
    connector's token behind its length, a `u32`, big-endian; and the
    connectee's token behind its length, the same way. The identity keys
    are not in it: each token names its own, by thumbprint."""
    ours, theirs = connector_token.encode("utf-8"), connectee_token.encode("utf-8")
    return b"".join(
        (_LABEL, connector_key, connectee_key, struct.pack(">I", len(ours)), ours, struct.pack(">I", len(theirs)), theirs)
    )


def signed(said: bytes, role: Role) -> bytes:
    """What `role` signs: the transcript, then its byte."""
    return said + (b"\x00" if role == "connector" else b"\x01")


def proven(said: bytes, role: Role, key: bytes, signature: bytes) -> bool:
    """Whether `signature` is `role`'s over the transcript `said`, by the
    P-256 public key `key`: ECDSA with SHA-256, the signature the 32 bytes
    of `r` then the 32 bytes of `s`. A key that is no uncompressed point
    of the curve signs nothing. Either value of `s` is accepted."""
    if len(key) != POINT_LEN or key[0] != 4 or len(signature) != SIGNATURE_LEN:
        return False
    try:
        public = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), key)
        r, s = int.from_bytes(signature[:32], "big"), int.from_bytes(signature[32:], "big")
        public.verify(encode_dss_signature(r, s), signed(said, role), ec.ECDSA(hashes.SHA256()))
        return True
    except (InvalidSignature, ValueError):
        return False


def seals(said: bytes, shared: bytes) -> tuple[Seal, Seal]:
    """The two directions the `shared` secret makes under the transcript
    `said`, `(connector, connectee)`: HKDF-SHA-256, the salt the SHA-256
    of the transcript, the input key the shared secret, and thirty-two
    bytes under each of two infos: `diverge connector`, the key of what
    the connector sends, and `diverge connectee`, the key of what the
    connectee sends."""
    salt = hashlib.sha256(said).digest()

    def drawn(info: bytes) -> Seal:
        return Seal(HKDF(algorithm=hashes.SHA256(), length=KEY_LEN, salt=salt, info=info).derive(shared))

    return drawn(_CONNECTOR), drawn(_CONNECTEE)
