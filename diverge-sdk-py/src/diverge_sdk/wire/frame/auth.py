"""Who is on the other end, and by what proof.

Three frames of type `0`, in order: the connector's `Offer`, the
connectee's `Answer`, and the connector's `Proof`; see `wire.handshake`
for the rules of the exchange. Either end may be the connector, so
every payload here is written and read alike.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

__all__ = [
    "POINT_LEN",
    "SIGNATURE_LEN",
    "THUMBPRINT_LEN",
    "AuthError",
    "AuthErrorKind",
    "Offer",
    "Answer",
    "Proof",
]

POINT_LEN = 65
"""The length of a public key, in bytes: a point of the curve P-256 in
the uncompressed form of SEC 1 2.3.3, the byte `4`, then the 32 bytes of
`x`, then the 32 bytes of `y`."""

SIGNATURE_LEN = 64
"""The length of a signature, in bytes: an ECDSA signature over P-256,
the 32 bytes of `r` followed by the 32 bytes of `s`."""

THUMBPRINT_LEN = 32
"""The length of a key's thumbprint, in bytes: an RFC 7638 SHA-256
thumbprint."""

AuthErrorKind = Literal["short", "no_token", "utf8", "long"]
"""Why an auth payload could not be read."""


class AuthError(Exception):
    """A payload that could not be read: fewer bytes than the fixed
    fields it begins with; no byte after them, where a token follows
    them; a token that is not UTF-8; or a byte after the signature,
    where nothing follows it. Its receiver closes the connection, and
    sends nothing."""

    kind: AuthErrorKind
    """Which."""

    def __init__(self, kind: AuthErrorKind) -> None:
        super().__init__(
            {
                "short": "the auth payload is shorter than its fixed fields",
                "no_token": "the auth payload holds no token",
                "utf8": "the auth payload's token is not utf-8",
                "long": "the auth payload holds bytes after its signature",
            }[kind]
        )
        self.kind = kind


def _fixed(data: bytes, at: int, length: int) -> bytes:
    """`length` bytes of a fixed field; fewer is `short`."""
    if len(data) < at + length:
        raise AuthError("short")
    return bytes(data[at : at + length])


def _token(data: bytes) -> str:
    """The token `data` is: every byte of it, as UTF-8, and at least one."""
    if not data:
        raise AuthError("no_token")
    try:
        return bytes(data).decode("utf-8")
    except UnicodeDecodeError as cause:
        raise AuthError("utf8") from cause


@dataclass(frozen=True, slots=True, repr=False)
class Offer:
    """The payload of the connector's first auth frame, the first frame
    of a connection.

    1. **The one-time key.** The first `POINT_LEN` bytes: a P-256 public
       key made for this connection and no other.
    2. **The identity key.** The next `POINT_LEN` bytes: the P-256
       public key the connector's token is bound to.
    3. **The token.** Every byte after them: an RFC 7519 JWT as UTF-8,
       and nothing else; no length, since WebSocket delimits the
       message.
    4. **Malformed.** A payload shorter than the two keys, a payload
       with no byte after them, and a token that is not UTF-8.
    """

    exchange: bytes
    """The connector's one-time public key."""
    key: bytes
    """The public key the connector's token is bound to."""
    token: str
    """The connector's token."""

    def __repr__(self) -> str:
        """The token is a credential, and never shown."""
        return f"Offer(exchange={self.exchange.hex()}, key={self.key.hex()}, token=<hidden>)"

    def encode(self) -> bytes:
        """The two keys, then the token's own bytes."""
        return self.exchange + self.key + self.token.encode("utf-8")

    @staticmethod
    def decode(data: bytes) -> Offer:
        """An offer read: short, no token, or not UTF-8 is the `AuthError`."""
        return Offer(_fixed(data, 0, POINT_LEN), _fixed(data, POINT_LEN, POINT_LEN), _token(data[2 * POINT_LEN :]))


@dataclass(frozen=True, slots=True, repr=False)
class Answer:
    """The payload of the connectee's one auth frame, in answer to an
    `Offer` it accepts.

    1. **The one-time key.** The first `POINT_LEN` bytes.
    2. **The identity key.** The next `POINT_LEN` bytes: the key the
       connectee's token is bound to.
    3. **The signature.** The next `SIGNATURE_LEN` bytes: an ECDSA
       signature by the identity key's private half, over the
       handshake's transcript as the connectee signs it.
    4. **The token.** Every byte after it: an RFC 7519 JWT as UTF-8.
    5. **Malformed.** A payload shorter than the two keys and the
       signature, a payload with no byte after them, and a token that
       is not UTF-8.
    """

    exchange: bytes
    """The connectee's one-time public key."""
    key: bytes
    """The public key the connectee's token is bound to."""
    signature: bytes
    """The connectee's signature over the transcript."""
    token: str
    """The connectee's token."""

    def __repr__(self) -> str:
        """The token is a credential, and never shown."""
        return (
            f"Answer(exchange={self.exchange.hex()}, key={self.key.hex()}, "
            f"signature={self.signature.hex()}, token=<hidden>)"
        )

    def encode(self) -> bytes:
        """The two keys, the signature, then the token's own bytes."""
        return self.exchange + self.key + self.signature + self.token.encode("utf-8")

    @staticmethod
    def decode(data: bytes) -> Answer:
        """An answer read: short, no token, or not UTF-8 is the `AuthError`."""
        return Answer(
            _fixed(data, 0, POINT_LEN),
            _fixed(data, POINT_LEN, POINT_LEN),
            _fixed(data, 2 * POINT_LEN, SIGNATURE_LEN),
            _token(data[2 * POINT_LEN + SIGNATURE_LEN :]),
        )


@dataclass(frozen=True, slots=True)
class Proof:
    """The payload of the connector's second auth frame, the handshake's
    last: exactly `SIGNATURE_LEN` bytes, an ECDSA signature by the
    private half of the connector's identity key over the transcript as
    the connector signs it. A payload of any other length is malformed."""

    signature: bytes
    """The connector's signature over the transcript."""

    def encode(self) -> bytes:
        """The signature's own bytes."""
        return self.signature

    @staticmethod
    def decode(data: bytes) -> Proof:
        """A proof read: short, or long, is the `AuthError`."""
        signature = _fixed(data, 0, SIGNATURE_LEN)
        if len(data) > SIGNATURE_LEN:
            raise AuthError("long")
        return Proof(signature)
