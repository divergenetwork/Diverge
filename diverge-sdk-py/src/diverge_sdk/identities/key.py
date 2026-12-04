"""An identity's key: the private half of what its tokens are bound
to."""

from __future__ import annotations

import json
import secrets
from typing import Any, NoReturn

from cryptography.hazmat.primitives.asymmetric import mldsa

from diverge_sdk.wire.handshake.thumbprint import thumbprint

from . import _base64url, _files
from .error import IdentityError
from .name import Paths

__all__ = ["Key"]

_KTY = "AKP"
"""The key type every key here is, RFC 9964."""

_ALG = "ML-DSA-87"
"""The algorithm every key here is for, RFC 9964."""

_FORMER = ("EC", "OKP")
"""The key types of the keys of former kinds -- rule 4: P-256, and
Ed25519."""

_SEED_LEN = 32
"""The bytes of the seed of FIPS 204 Algorithm 1 a key is made from."""


class Key:
    """An identity's key on this host: an ML-DSA-87 key pair, FIPS 204,
    whose public half every access token of the identity is bound to --
    by its thumbprint, in the token's `cnf.jkt` -- and whose private half
    signs each proof sent to the issuer and each handshake the identity
    is presented in. The same key the Rust and TypeScript SDKs read and
    write, in the same file. The rules:

    1. **One per identity, per host.** The key is kept beside the
       identity's file, as `<subject>.key`, and never leaves the host.
    2. **Made by itself, when first needed.** A login makes the key
       where the identity has none, and so does the first token asked
       for of an identity that was signed in before it had one.
    3. **Never replaced.** A key that exists is the identity's for as
       long as the identity is on the host: the issuer binds the
       identity's refresh token to it at the login, and no other key
       spends that refresh token. An identity whose key file was taken
       away signs in again.
    4. **A key of another kind is none.** A key file that holds a P-256
       key or an Ed25519 key -- `kty` `EC` or `OKP`, what a key was
       before keys were ML-DSA-87 -- is read as no key, and replaced by
       a new one. The refresh token the issuer bound to the former key
       is spent by no other, so the identity signs in again -- see the
       `rekeyed` error.
    5. **Sent only as its public half.** The public half goes to the
       issuer inside each proof, and to a peer in each handshake. The
       private half is read by this module alone, to sign.
    6. **Kept as the file is.** Written whole to a staging file, made
       owner-only, and renamed over the key, under the identity's lock.
       The file is the key as a private JSON Web Key of RFC 9964,
       pretty-printed as the Rust writes it: `kty` `AKP`, `alg`
       `ML-DSA-87`, `pub` the public key's 2592 bytes and `priv` the
       32-byte seed of FIPS 204 Algorithm 1 the key is made from, each
       as unpadded base64url. A file whose `pub` is not its `priv`'s is
       not a key this module wrote.
    7. **Gone with the identity.** Removing an identity removes its
       key.
    8. **Hedged signatures.** Each signature is FIPS 204 Algorithm 2,
       `ML-DSA.Sign`, pure, with the empty context, hedged with 32 fresh
       bytes of the system's randomness: OpenSSL's own default.

    It prints, reprs and formats as `Key(<hidden>)`, and refuses to be
    pickled. Its `sign` is what a handshake's signer is.
    """

    __slots__ = ("_seed", "_private", "_public")

    def __init__(self, seed: bytes) -> None:
        """The key the 32-byte `seed` makes: FIPS 204 Algorithm 6,
        `ML-DSA.KeyGen_internal`."""
        if len(seed) != _SEED_LEN:
            raise ValueError(f"an ML-DSA-87 seed is {_SEED_LEN} bytes, not {len(seed)}")
        self._seed = bytes(seed)
        self._private = mldsa.MLDSA87PrivateKey.from_seed_bytes(self._seed)
        self._public = self._private.public_key().public_bytes_raw()

    @staticmethod
    def _generate() -> Key:
        """A new key, from 32 bytes of the system's randomness."""
        return Key(secrets.token_bytes(_SEED_LEN))

    def public(self) -> bytes:
        """The public half: the encoded ML-DSA-87 public key, 2592
        bytes, `wire.frame.auth.PUBLIC_KEY_LEN`."""
        return self._public

    def jwk(self) -> str:
        """The public half as the JSON Web Key a proof carries, RFC 9964:
        `{"kty":"AKP","alg":"ML-DSA-87","pub":"..."}`, those three
        members and no other."""
        return f'{{"kty":"{_KTY}","alg":"{_ALG}","pub":"{_base64url.encode(self._public)}"}}'

    def thumbprint(self) -> bytes:
        """The public half's RFC 7638 thumbprint: what a token bound to
        this key carries as `cnf.jkt`."""
        return thumbprint(self._public)

    async def sign(self, message: bytes) -> bytes:
        """The ML-DSA-87 signature of `message`, FIPS 204 Algorithm 2,
        pure, with the empty context, hedged -- rule 8: its 4627 bytes,
        `wire.frame.auth.SIGNATURE_LEN`. What makes a key the
        handshake's `Signer`."""
        return self._sign(message)

    def _sign(self, message: bytes) -> bytes:
        """`sign`, on the calling thread: what a proof is signed with."""
        return self._private.sign(message)

    def __repr__(self) -> str:
        return "Key(<hidden>)"

    __str__ = __repr__

    def __format__(self, spec: str) -> str:
        return "Key(<hidden>)"

    def __reduce__(self) -> NoReturn:
        raise TypeError("a key is not pickled")



async def read(paths: Paths) -> Key | None:
    """The key at `paths`, or `None` when there is no such file, or the
    file holds a key of a former kind -- rule 4. Any other file that is
    not a key this module, or the Rust's, wrote is `key`. The caller
    holds the lock."""
    try:
        data = await _files.read(paths.key)
    except OSError as error:
        raise IdentityError("io", path=paths.key, cause=error) from error
    if data is None:
        return None

    def not_one(why: str) -> IdentityError:
        return IdentityError("key", path=paths.key, why=why)

    try:
        stored: Any = json.loads(data.decode("utf-8"))
    except ValueError as error:
        raise not_one(str(error)) from None
    if not isinstance(stored, dict):
        raise not_one("it is not a JSON object")
    fields: dict[str, Any] = stored  # pyright: ignore[reportUnknownVariableType]
    # `kty` is required; `alg`, `pub` and `priv` are absent from a key
    # of a former kind, and read as empty, as the Rust's defaults have
    # them.
    kty = fields.get("kty")
    alg, public, private = (fields.get(member, "") for member in ("alg", "pub", "priv"))
    if not (isinstance(kty, str) and isinstance(alg, str) and isinstance(public, str) and isinstance(private, str)):
        raise not_one("it lacks `kty`, or its `kty`, `alg`, `pub` or `priv` is not text")
    if kty in _FORMER:
        return None
    if kty != _KTY or alg != _ALG:
        raise not_one("it is not an ML-DSA-87 key")
    seed = _base64url.decode(private, False)
    if seed is None:
        raise not_one("its private part is not base64url")
    if len(seed) != _SEED_LEN:
        raise not_one("its private part is not a 32-byte seed")
    key = Key(seed)
    # The public part is the private part's own: a file whose two
    # halves disagree was not written here.
    if _base64url.encode(key.public()) != public:
        raise not_one("its public part is not its private part's")
    return key


async def write(paths: Paths, key: Key) -> None:
    """Write `key` at `paths`, as rule 6 says. The caller holds the
    lock, and the folder exists."""
    stored = {"kty": _KTY, "alg": _ALG, "pub": _base64url.encode(key.public()), "priv": _base64url.encode(key._seed)}  # pyright: ignore[reportPrivateUsage]
    await _files.write_whole(paths.key_staging, paths.key, _files.pretty(stored), lambda path, error: IdentityError("io", path=path, cause=error))


async def ensure(paths: Paths) -> tuple[Key, bool]:
    """The key at `paths`, made and written where there is none -- rules
    2 and 4 -- and whether it was made now. The caller holds the lock,
    and the folder exists."""
    found = await read(paths)
    if found is not None:
        return found, False
    made = Key._generate()  # pyright: ignore[reportPrivateUsage]
    await write(paths, made)
    return made, True
