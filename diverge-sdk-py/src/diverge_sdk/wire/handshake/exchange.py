"""An end's one-time key pair."""

from __future__ import annotations

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

__all__ = ["Exchange"]


class Exchange:
    """One end's one-time P-256 key pair: made for one handshake, its
    public half sent, and its private half spent on the one agreement
    and let go."""

    __slots__ = ("_private", "public")

    def __init__(self) -> None:
        """A new pair, from the operating system's randomness."""
        self._private = ec.generate_private_key(ec.SECP256R1())
        self.public = self._private.public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)
        """The public half, as it is sent: the uncompressed point."""

    def agree(self, theirs: bytes) -> bytes | None:
        """The secret this pair and `theirs`, the other end's public
        half, share: the 32 bytes of the `x` coordinate of the
        elliptic-curve Diffie-Hellman point, SEC 1 3.3.1; or `None` where
        `theirs` is not an uncompressed point of the curve, which ends
        the handshake."""
        if not theirs or theirs[0] != 4:
            return None
        try:
            public = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), theirs)
            return self._private.exchange(ec.ECDH(), public)
        except ValueError:
            return None
