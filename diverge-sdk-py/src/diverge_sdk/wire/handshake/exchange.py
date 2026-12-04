"""The one-time key exchange: X25519 and ML-KEM-1024, together."""

from __future__ import annotations

import secrets

from cryptography.hazmat.primitives.asymmetric import mlkem, x25519

from ..frame.auth import CIPHERTEXT_LEN, ENCAPSULATION_KEY_LEN, EXCHANGE_LEN

__all__ = ["SHARED_LEN", "Shared", "Offered", "Answered"]

SHARED_LEN = 64
"""The length of the input key the session keys are drawn from, in
bytes: the ML-KEM-1024 shared secret, then the X25519 one."""


class Shared:
    """What the exchange agrees on: the ML-KEM-1024 shared secret's 32
    bytes, then the X25519 shared secret's 32."""

    __slots__ = ("_bytes",)

    def __init__(self, kem: bytes, x25519_secret: bytes) -> None:
        """The input key, `kem || x25519_secret`."""
        self._bytes = kem + x25519_secret

    @staticmethod
    def of(kem: bytes, private: x25519.X25519PrivateKey, theirs: bytes) -> Shared | None:
        """The input key of the ML-KEM shared secret `kem` and the X25519
        secret `private` shares with `theirs`, or `None` where that
        X25519 secret is all zero: the other end's one-time key is a
        point of small order, and the exchange yields nothing.
        `cryptography` refuses such an exchange with a `ValueError`."""
        if len(theirs) != EXCHANGE_LEN:
            return None
        try:
            agreed = private.exchange(x25519.X25519PublicKey.from_public_bytes(theirs))
        except ValueError:
            return None
        if agreed == bytes(EXCHANGE_LEN):
            return None
        return Shared(kem, agreed)

    def bytes(self) -> bytes:
        """The input key's bytes."""
        return self._bytes

    def __repr__(self) -> str:
        return "Shared(<hidden>)"


class Offered:
    """The connector's one-time keys: an X25519 secret and an ML-KEM-1024
    decapsulation key, made for one handshake, their public halves sent
    in its `Offer`, and their private halves spent on the one agreement
    and let go."""

    __slots__ = ("_x25519", "_kem")

    def __init__(self, x25519_seed: bytes | None = None, kem_seed: bytes | None = None) -> None:
        """New keys, from the system's randomness: 32 bytes for the
        X25519 secret, and the 64 bytes `d || z` of FIPS 203 Algorithm
        19 for the ML-KEM-1024 key pair. Either seed given is used in
        its place."""
        self._x25519 = x25519.X25519PrivateKey.from_private_bytes(x25519_seed if x25519_seed is not None else secrets.token_bytes(32))
        self._kem = mlkem.MLKEM1024PrivateKey.from_seed_bytes(kem_seed if kem_seed is not None else secrets.token_bytes(64))

    def exchange(self) -> bytes:
        """The public X25519 key, as it is sent."""
        return self._x25519.public_key().public_bytes_raw()

    def encapsulation(self) -> bytes:
        """The encapsulation key, as it is sent."""
        return self._kem.public_key().public_bytes_raw()

    def agree(self, theirs: bytes, ciphertext: bytes) -> Shared | None:
        """What these keys and the connectee's answer agree on: its
        X25519 key `theirs` and the `ciphertext` it encapsulated to this
        end's encapsulation key. `None` where the X25519 shared secret is
        all zero. A ciphertext that is not the encapsulation of anything
        decapsulates, as FIPS 203 has it, to a secret the connectee does
        not hold, and the first sealed frame does not open."""
        if len(ciphertext) != CIPHERTEXT_LEN:
            return None
        kem = self._kem.decapsulate(ciphertext)
        return Shared.of(kem, self._x25519, theirs)

    def __repr__(self) -> str:
        return "Offered(<hidden>)"


class Answered:
    """What the connectee answers an offer with: its own one-time X25519
    public key and the ML-KEM-1024 ciphertext, both sent in its
    `Answer`, and what the two agree on."""

    __slots__ = ("exchange", "ciphertext", "shared")

    exchange: bytes
    """The connectee's one-time X25519 public key."""
    ciphertext: bytes
    """The ciphertext, encapsulated to the connector's encapsulation
    key."""
    shared: Shared
    """What the exchange agrees on."""

    def __init__(self, exchange: bytes, ciphertext: bytes, shared: Shared) -> None:
        self.exchange = exchange
        self.ciphertext = ciphertext
        self.shared = shared

    @staticmethod
    def new(theirs: bytes, encapsulation: bytes, x25519_seed: bytes | None = None) -> Answered | None:
        """The answer to the connector's X25519 key `theirs` and its
        `encapsulation` key, from the system's randomness: a one-time
        X25519 secret, spent at once (`x25519_seed` in its place where
        given), and the randomness of FIPS 203 Algorithm 17, which
        `cryptography` draws itself. `None` where the encapsulation key
        is not one -- its coefficients not reduced, FIPS 203 7.2, which
        OpenSSL's import checks -- or the X25519 shared secret is all
        zero."""
        if len(encapsulation) != ENCAPSULATION_KEY_LEN:
            return None
        try:
            key = mlkem.MLKEM1024PublicKey.from_public_bytes(encapsulation)
        except ValueError:
            return None
        secret = x25519.X25519PrivateKey.from_private_bytes(x25519_seed if x25519_seed is not None else secrets.token_bytes(32))
        exchange = secret.public_key().public_bytes_raw()
        kem, ciphertext = key.encapsulate()
        shared = Shared.of(kem, secret, theirs)
        if shared is None:
            return None
        return Answered(exchange, ciphertext, shared)

    def __repr__(self) -> str:
        return f"Answered(exchange={self.exchange.hex()}, ciphertext={self.ciphertext.hex()}, shared=<hidden>)"
