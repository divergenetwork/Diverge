"""An identity's key: the private half of what its tokens are bound
to."""

from __future__ import annotations

import hashlib
import json
from typing import Any, NoReturn

from cryptography.exceptions import UnsupportedAlgorithm
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature

from . import _base64url, _files
from .error import IdentityError
from .name import Paths

__all__ = ["Key"]

_KTY = "EC"
"""The key type every key here is."""

_CRV = "P-256"
"""The curve every key here is on."""

_FORMER = "OKP"
"""The key type of a key of the former kind -- rule 4."""

POINT_LEN = 65
"""The bytes of a P-256 point in the uncompressed form."""

SIGNATURE_LEN = 64
"""The bytes of an ES256 signature: `r` then `s`."""

_SCALAR_LEN = 32
"""The bytes of a P-256 private scalar."""


class Key:
    """An identity's key on this host: a P-256 key pair, whose public
    half every access token of the identity is bound to -- by its
    thumbprint, in the token's `cnf.jkt` -- and whose private half signs
    each proof sent to the issuer and each handshake the identity is
    presented in. The same key the Rust and TypeScript SDKs read and
    write, in the same file. The rules:

    1. **One per identity, per host.** The key is kept beside the
       identity's file, as `<subject>.key`, and never leaves the host.
    2. **Made by itself, when first needed.** A login makes the key
       where the identity has none, and so does the first token asked
       for of an identity that was signed in before it had one.
    3. **Never replaced.** A key that exists is the identity's for as
       long as the identity is on the host: the issuer binds the
       identity's refresh token to it at the login, and no other key
       spends that refresh token.
    4. **A key of another kind is none.** A key file that holds an
       Ed25519 key -- `kty` `OKP`, what a key was before tokens were
       bound as RFC 9449 binds them -- is read as no key, and replaced
       by a new one.
    5. **Sent only as its public half.** The private half is read by
       this module alone, to sign.
    6. **Kept as the file is.** Written whole to a staging file, made
       owner-only, and renamed over the key, under the identity's lock.
       The file is a JSON Web Key, RFC 7518 §6.2, private part
       included, pretty-printed as the Rust writes it:
       `{"kty":"EC","crv":"P-256","x":...,"y":...,"d":...}`.
    7. **Gone with the identity.** Removing an identity removes its
       key.

    It prints, reprs and formats as `Key(<hidden>)`, and refuses to be
    pickled. Its `sign` is what a handshake's signer is.
    """

    __slots__ = ("_private", "_public")

    def __init__(self, private: ec.EllipticCurvePrivateKey) -> None:
        """The key whose private half is `private`, a P-256 key."""
        self._private = private
        numbers = private.public_key().public_numbers()
        self._public = b"\x04" + numbers.x.to_bytes(32, "big") + numbers.y.to_bytes(32, "big")

    @staticmethod
    def _from_scalar(scalar: bytes) -> Key | None:
        """The key whose private scalar is `scalar` -- twenty-four to
        thirty-two bytes, big-endian, as the Rust's `from_slice` takes
        one -- or `None` where it is no scalar of the curve."""
        if not 24 <= len(scalar) <= _SCALAR_LEN:
            return None
        try:
            return Key(ec.derive_private_key(int.from_bytes(scalar, "big"), ec.SECP256R1()))
        except (ValueError, UnsupportedAlgorithm):
            return None

    @staticmethod
    def _generate() -> Key:
        """A new key, from the system's randomness."""
        return Key(ec.generate_private_key(ec.SECP256R1()))

    def _scalar(self) -> bytes:
        """The private scalar, thirty-two bytes: for the key file
        alone."""
        return self._private.private_numbers().private_value.to_bytes(_SCALAR_LEN, "big")

    def public(self) -> bytes:
        """The public half: the uncompressed point, sixty-five bytes."""
        return self._public

    def _coordinates(self) -> tuple[str, str]:
        """The two coordinates of the public half, each as unpadded
        base64url."""
        return _base64url.encode(self._public[1:33]), _base64url.encode(self._public[33:65])

    def jwk(self) -> str:
        """The public half as the JSON Web Key a proof carries:
        `{"kty":"EC","crv":"P-256","x":"...","y":"..."}`, those four
        members and no other."""
        x, y = self._coordinates()
        return f'{{"kty":"{_KTY}","crv":"{_CRV}","x":"{x}","y":"{y}"}}'

    def thumbprint(self) -> bytes:
        """The public half's RFC 7638 thumbprint: what a token bound to
        this key carries as `cnf.jkt`."""
        return thumbprint(self._public)

    async def sign(self, message: bytes) -> bytes:
        """The ECDSA signature of `message` over P-256 with SHA-256,
        FIPS 186-4: the 32 bytes of `r` then the 32 bytes of `s`. What
        makes a key the handshake's `Signer`."""
        return self._sign(message)

    def _sign(self, message: bytes) -> bytes:
        """`sign`, on the calling thread: what a proof is signed with."""
        r, s = decode_dss_signature(self._private.sign(message, ec.ECDSA(hashes.SHA256())))
        return r.to_bytes(32, "big") + s.to_bytes(32, "big")

    def __repr__(self) -> str:
        return "Key(<hidden>)"

    __str__ = __repr__

    def __format__(self, spec: str) -> str:
        return "Key(<hidden>)"

    def __reduce__(self) -> NoReturn:
        raise TypeError("a key is not pickled")


def thumbprint(point: bytes) -> bytes:
    """The RFC 7638 SHA-256 thumbprint of the P-256 public key `point`,
    an uncompressed point: the SHA-256 of
    `{"crv":"P-256","kty":"EC","x":"<x>","y":"<y>"}`."""
    x, y = _base64url.encode(point[1:33]), _base64url.encode(point[33:65])
    return hashlib.sha256(f'{{"crv":"P-256","kty":"EC","x":"{x}","y":"{y}"}}'.encode("ascii")).digest()


async def read(paths: Paths) -> Key | None:
    """The key at `paths`, or `None` when there is no such file, or the
    file holds a key of the former kind -- rule 4. Any other file that
    is not a key this module, or the Rust's, wrote is `key`. The caller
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
    kty, crv, x, y, d = (fields.get(member) for member in ("kty", "crv", "x", "y", "d"))
    if not (isinstance(kty, str) and isinstance(crv, str) and isinstance(x, str) and isinstance(d, str)) or not (y is None or isinstance(y, str)):
        raise not_one("it lacks `kty`, `crv`, `x` or `d` as text")
    if kty == _FORMER:
        return None
    if kty != _KTY or crv != _CRV:
        raise not_one("it is not a P-256 key")
    scalar = _base64url.decode(d, False)
    if scalar is None:
        raise not_one("its private part is not base64url")
    key = Key._from_scalar(scalar)  # pyright: ignore[reportPrivateUsage]
    if key is None:
        raise not_one("its private part is no key of the curve")
    # The public part is the private part's own: a file whose two
    # halves disagree was not written here.
    if key._coordinates() != (x, y or ""):  # pyright: ignore[reportPrivateUsage]
        raise not_one("its public part is not its private part's")
    return key


async def write(paths: Paths, key: Key) -> None:
    """Write `key` at `paths`, as rule 6 says. The caller holds the
    lock, and the folder exists."""
    x, y = key._coordinates()  # pyright: ignore[reportPrivateUsage]
    stored = {"kty": _KTY, "crv": _CRV, "x": x, "y": y, "d": _base64url.encode(key._scalar())}  # pyright: ignore[reportPrivateUsage]
    await _files.write_whole(paths.key_staging, paths.key, _files.pretty(stored), lambda path, error: IdentityError("io", path=path, cause=error))


async def ensure(paths: Paths) -> Key:
    """The key at `paths`, made and written where there is none --
    rules 2 and 4. The caller holds the lock, and the folder exists."""
    found = await read(paths)
    if found is not None:
        return found
    made = Key._generate()  # pyright: ignore[reportPrivateUsage]
    await write(paths, made)
    return made
