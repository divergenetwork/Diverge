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
    "EXCHANGE_LEN",
    "ENCAPSULATION_KEY_LEN",
    "CIPHERTEXT_LEN",
    "PUBLIC_KEY_LEN",
    "SIGNATURE_LEN",
    "THUMBPRINT_LEN",
    "AuthError",
    "AuthErrorKind",
    "Offer",
    "Answer",
    "Proof",
]

EXCHANGE_LEN = 32
"""The length of a one-time X25519 public key, in bytes: the
u-coordinate of a point of Curve25519, little-endian, RFC 7748 5."""

ENCAPSULATION_KEY_LEN = 1568
"""The length of a one-time ML-KEM-1024 encapsulation key, in bytes: its
encoding as FIPS 203 7.1 lays it out."""

CIPHERTEXT_LEN = 1568
"""The length of an ML-KEM-1024 ciphertext, in bytes: its encoding as
FIPS 203 7.2 lays it out."""

PUBLIC_KEY_LEN = 2592
"""The length of an identity's public key, in bytes: an ML-DSA-87 public
key, encoded as FIPS 204 Algorithm 22 encodes one."""

SIGNATURE_LEN = 4627
"""The length of a signature, in bytes: an ML-DSA-87 signature, encoded
as FIPS 204 Algorithm 26 encodes one."""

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
    of a connection: its two one-time public keys, its identity's public
    key, then its token.

    1. **The one-time X25519 key.** The first `EXCHANGE_LEN` bytes: an
       X25519 public key made for this connection and no other.
    2. **The one-time encapsulation key.** The next
       `ENCAPSULATION_KEY_LEN` bytes: an ML-KEM-1024 encapsulation key
       made for this connection and no other.
    3. **The identity key.** The next `PUBLIC_KEY_LEN` bytes: the
       ML-DSA-87 public key the connector's token is bound to.
    4. **The token.** Every byte after them: an RFC 7519 JWT as UTF-8,
       and nothing else; no length, since WebSocket delimits the
       message.
    5. **Malformed.** A payload shorter than the three keys, a payload
       with no byte after them, and a token that is not UTF-8.
    """

    exchange: bytes
    """The connector's one-time X25519 public key."""
    encapsulation: bytes
    """The connector's one-time ML-KEM-1024 encapsulation key."""
    key: bytes
    """The public key the connector's token is bound to."""
    token: str
    """The connector's token."""

    def __repr__(self) -> str:
        """The token is a credential, and never shown."""
        return (
            f"Offer(exchange={self.exchange.hex()}, encapsulation={self.encapsulation.hex()}, "
            f"key={self.key.hex()}, token=<hidden>)"
        )

    def encode(self) -> bytes:
        """The three keys, then the token's own bytes."""
        return self.exchange + self.encapsulation + self.key + self.token.encode("utf-8")

    @staticmethod
    def decode(data: bytes) -> Offer:
        """An offer read: short, no token, or not UTF-8 is the `AuthError`."""
        at = 0
        exchange = _fixed(data, at, EXCHANGE_LEN)
        at += EXCHANGE_LEN
        encapsulation = _fixed(data, at, ENCAPSULATION_KEY_LEN)
        at += ENCAPSULATION_KEY_LEN
        key = _fixed(data, at, PUBLIC_KEY_LEN)
        at += PUBLIC_KEY_LEN
        return Offer(exchange, encapsulation, key, _token(data[at:]))


@dataclass(frozen=True, slots=True, repr=False)
class Answer:
    """The payload of the connectee's one auth frame, in answer to an
    `Offer` it accepts: its one-time public key, the ciphertext
    encapsulated to the connector's encapsulation key, its identity's
    public key, its signature, then its token.

    1. **The one-time X25519 key.** The first `EXCHANGE_LEN` bytes: an
       X25519 public key made for this connection and no other.
    2. **The ciphertext.** The next `CIPHERTEXT_LEN` bytes: an
       ML-KEM-1024 ciphertext, encapsulated to the encapsulation key of
       the `Offer` it answers.
    3. **The identity key.** The next `PUBLIC_KEY_LEN` bytes: the
       ML-DSA-87 public key the connectee's token is bound to.
    4. **The signature.** The next `SIGNATURE_LEN` bytes: an ML-DSA-87
       signature by the identity key's private half, over the
       handshake's transcript as the connectee signs it.
    5. **The token.** Every byte after it: an RFC 7519 JWT as UTF-8.
    6. **Malformed.** A payload shorter than its fixed fields, a payload
       with no byte after them, and a token that is not UTF-8.
    """

    exchange: bytes
    """The connectee's one-time X25519 public key."""
    ciphertext: bytes
    """The ciphertext encapsulated to the connector's encapsulation
    key."""
    key: bytes
    """The public key the connectee's token is bound to."""
    signature: bytes
    """The connectee's signature over the transcript."""
    token: str
    """The connectee's token."""

    def __repr__(self) -> str:
        """The token is a credential, and never shown."""
        return (
            f"Answer(exchange={self.exchange.hex()}, ciphertext={self.ciphertext.hex()}, "
            f"key={self.key.hex()}, signature={self.signature.hex()}, token=<hidden>)"
        )

    def encode(self) -> bytes:
        """The one-time key, the ciphertext, the identity key, the
        signature, then the token's own bytes."""
        return self.exchange + self.ciphertext + self.key + self.signature + self.token.encode("utf-8")

    @staticmethod
    def decode(data: bytes) -> Answer:
        """An answer read: short, no token, or not UTF-8 is the `AuthError`."""
        at = 0
        exchange = _fixed(data, at, EXCHANGE_LEN)
        at += EXCHANGE_LEN
        ciphertext = _fixed(data, at, CIPHERTEXT_LEN)
        at += CIPHERTEXT_LEN
        key = _fixed(data, at, PUBLIC_KEY_LEN)
        at += PUBLIC_KEY_LEN
        signature = _fixed(data, at, SIGNATURE_LEN)
        at += SIGNATURE_LEN
        return Answer(exchange, ciphertext, key, signature, _token(data[at:]))


@dataclass(frozen=True, slots=True)
class Proof:
    """The payload of the connector's second auth frame, the handshake's
    last: exactly `SIGNATURE_LEN` bytes, an ML-DSA-87 signature by the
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
