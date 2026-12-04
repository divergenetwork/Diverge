"""One direction of a connection, encrypted."""

from __future__ import annotations

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

__all__ = ["KEY_LEN", "Broken", "Seal"]

KEY_LEN = 32
"""The length of a session key, in bytes: one of the two the
`handshake` draws with HKDF-SHA-384 from its hybrid ML-KEM-1024 and
X25519 shared secret."""

_NONCE_LEN = 12
_COUNT_END = 1 << 64


class Broken(Exception):
    """A message that could not be sealed, or did not open."""

    def __init__(self) -> None:
        super().__init__("a sealed message could not be sealed, or did not open")


class Seal:
    """One direction of a connection past its handshake: the key that
    direction's messages are encrypted under, and how many it has
    carried. An end holds two: the one it seals what it sends with, and
    the one it opens what it receives with; the other end holds the same
    two the other way round. The rules:

    1. **The cipher.** AES-256-GCM, NIST SP 800-38D: the message is the
       ciphertext of one whole frame, followed by its sixteen-byte tag.
       No additional data is authenticated.
    2. **The nonce.** Twelve bytes: four zero bytes, then the count of
       messages this direction carried before this one, as a `u64`,
       big-endian. The first message's count is `0`. The nonce is never
       sent: each end counts.
    3. **In order, once.** A message opens only under the count it was
       sealed under, so a message dropped, repeated, reordered or
       altered does not open, and neither does one sealed under the
       other direction's key.
    4. **A message that does not open ends the connection.** Nothing
       says why, and nothing after it is read.
    5. **The count does not wrap.** A direction that has carried 2^64
       messages carries no more.

    Sealing and opening are synchronous here, so the order of the calls
    is the order of the messages, and the count is this object's."""

    __slots__ = ("_cipher", "_count")

    def __init__(self, key: bytes) -> None:
        """The direction whose key is `key`, thirty-two bytes, having
        carried nothing."""
        if len(key) != KEY_LEN:
            raise ValueError(f"a session key is {KEY_LEN} bytes, not {len(key)}")
        self._cipher = AESGCM(key)
        self._count = 0

    def _nonce(self) -> bytes:
        """The nonce of the next message, the count moved on past it:
        rules 2 and 5."""
        if self._count >= _COUNT_END:
            raise Broken()
        nonce = self._count.to_bytes(_NONCE_LEN, "big")
        self._count += 1
        return nonce

    def seal(self, frame: bytes) -> bytes:
        """`frame`, sealed as this direction's next message."""
        return self._cipher.encrypt(self._nonce(), frame, None)

    def open(self, message: bytes) -> bytes:
        """The frame `message` holds, opened as this direction's next
        message; `Broken` for one that does not: rules 3 and 4."""
        try:
            return self._cipher.decrypt(self._nonce(), message, None)
        except InvalidTag as cause:
            raise Broken() from cause

    def __repr__(self) -> str:
        return "Seal(<hidden>)"
