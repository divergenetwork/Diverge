"""The cache, and verifying a token by it."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Callable
from typing import Any

import httpx
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, ed25519, padding, rsa
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature

from .. import _base64url
from .._claims import claims, is_i64, segment
from ._entry import Entry, Jwk
from ._fetch import fetch
from .error import VerifyError
from .verified import Verified

__all__ = ["KeySets"]

_HASHES: dict[str, type[hashes.HashAlgorithm]] = {"256": hashes.SHA256, "384": hashes.SHA384, "512": hashes.SHA512}

_ASYMMETRIC = frozenset(["RS256", "RS384", "RS512", "PS256", "PS384", "PS512", "ES256", "ES384", "EdDSA"])
"""The algorithms a key set can check -- rule 2."""

_SYMMETRIC = frozenset(["HS256", "HS384", "HS512"])
"""The algorithms a JWT header may name that no key set checks: the
shared-secret ones."""

_CURVES: dict[str, tuple[str, ec.EllipticCurve, int]] = {
    "ES256": ("P-256", ec.SECP256R1(), 32),
    "ES384": ("P-384", ec.SECP384R1(), 48),
}
"""Each ECDSA algorithm's curve, as a JWK names it, and its coordinate
length."""

_LEEWAY = 60
"""The leeway, in seconds, `exp` is checked with."""


class KeySets:
    """Every issuer's key set, as far as it has been fetched: the cache
    a verification takes -- see the rules. One entry per issuer, each
    refreshed in its own turn, apart from the others. Every fetch
    follows no redirect.

    It makes its own HTTP client where it is given none, and lets it go
    at `aclose()`; one it is given is its giver's.
    """

    __slots__ = ("_entries", "_turns", "_http", "_own", "lifetime")

    lifetime: float
    """How long a key set is held, in seconds, where its issuer names no
    `max-age`."""

    def __init__(self, lifetime: float, http: httpx.AsyncClient | None = None) -> None:
        """An empty cache, whose key sets are held for `lifetime`
        seconds where the issuer's answer names no `max-age`, fetching
        with `http` -- a client that follows no redirect -- or with one
        of its own."""
        self._entries: dict[str, Entry] = {}
        self._turns: dict[str, asyncio.Lock] = {}
        self._own = http is None
        self._http = http if http is not None else httpx.AsyncClient(follow_redirects=False, timeout=None)
        self.lifetime = lifetime

    async def aclose(self) -> None:
        """Let the HTTP client go, where it is the cache's own."""
        if self._own:
            await self._http.aclose()

    async def verify(self, token: str, trusted: Callable[[str], bool], audience: str | None) -> Verified:
        """`token`, an access token bound to a key, judged -- see the
        rules: its issuer accepted by `trusted`, its signature that
        issuer's, it unexpired, its `aud` holding `audience` where one
        is given, and its `cnf` naming a key's thumbprint, else
        `unbound`. The answer is who it names, and that thumbprint."""
        read = claims(token)
        issuer = read.iss if read is not None else None
        if issuer is None:
            raise VerifyError("malformed")
        if not trusted(issuer):
            raise VerifyError("untrusted", issuer=issuer)
        header = segment(token, 0)
        if not isinstance(header, dict):
            raise VerifyError("malformed")
        fields: dict[str, Any] = header  # pyright: ignore[reportUnknownVariableType]
        alg, kid = fields.get("alg"), fields.get("kid")
        if not isinstance(alg, str):
            raise VerifyError("malformed")
        if alg not in _ASYMMETRIC:
            raise VerifyError("algorithm", alg=alg) if alg in _SYMMETRIC else VerifyError("malformed")
        if not isinstance(kid, str):
            raise VerifyError("malformed")
        entry = await self._keys(issuer, kid)
        jwk = entry.find(kid)
        if jwk is None:
            raise VerifyError("unknown_key", issuer=issuer, kid=kid)
        parts = token.split(".")
        signature = _base64url.decode(parts[2], True) if len(parts) == 3 else None
        if signature is None:
            raise VerifyError("invalid", why="the token is no signed JWT")
        _check(alg, jwk, signature, f"{parts[0]}.{parts[1]}".encode("ascii", "replace"))
        payload = segment(token, 1)
        if not isinstance(payload, dict):
            raise VerifyError("invalid", why="the token's claims are no JSON object")
        checked: dict[str, Any] = payload  # pyright: ignore[reportUnknownVariableType]
        if "exp" not in checked or "iss" not in checked or "sub" not in checked:
            raise VerifyError("invalid", why="MissingRequiredClaim")
        exp, iss, sub, aud = checked["exp"], checked["iss"], checked["sub"], checked.get("aud")
        if not is_i64(exp):
            raise VerifyError("invalid", why="the token's `exp` is no integer")
        if exp < int(time.time()) - _LEEWAY:
            raise VerifyError("invalid", why="ExpiredSignature")
        if iss != issuer:
            raise VerifyError("invalid", why="InvalidIssuer")
        if not isinstance(sub, str):
            raise VerifyError("invalid", why="the token's `sub` is no string")
        if audience is not None:
            held: list[Any] | None = [aud] if isinstance(aud, str) else aud if isinstance(aud, list) else None  # pyright: ignore[reportUnknownVariableType]
            if held is None or audience not in held:
                raise VerifyError("invalid", why="InvalidAudience")
        thumbprint = read.cnf.thumbprint() if read is not None and read.cnf is not None else None
        if thumbprint is None:
            raise VerifyError("unbound")
        return Verified(issuer=issuer, subject=sub, expires=exp, thumbprint=thumbprint)

    async def _keys(self, issuer: str, kid: str) -> Entry:
        """`issuer`'s keys, as they stand for `kid` -- rule 3: the
        entry used where it settles `kid`; else, in the issuer's turn,
        the entry looked at again, and only then a fetch, the entry
        replaced."""
        entry = self._entries.get(issuer)
        if entry is not None and entry.settles(kid, time.monotonic()):
            return entry
        turn = self._turns.setdefault(issuer, asyncio.Lock())
        async with turn:
            entry = self._entries.get(issuer)
            if entry is not None and entry.settles(kid, time.monotonic()):
                return entry
            entry = await fetch(self._http, issuer, self.lifetime)
            self._entries[issuer] = entry
            return entry

    def __repr__(self) -> str:
        return f"KeySets(lifetime={self.lifetime!r}, issuers={sorted(self._entries)!r})"


def _b64(jwk: Jwk, member: str) -> bytes:
    """`jwk`'s `member`, base64url-decoded; one absent or not base64url
    is `invalid`."""
    value = jwk.get(member)
    data = _base64url.decode(value, True) if isinstance(value, str) else None
    if data is None:
        raise VerifyError("invalid", why=f"the issuer's key has no `{member}`")
    return data


def _check(alg: str, jwk: Jwk, signature: bytes, signed: bytes) -> None:
    """The signature checked by the issuer's key `jwk`, with `alg`; a
    key not of the algorithm's family, or a signature that does not
    check, is `invalid`."""
    kty = jwk.get("kty")
    try:
        if alg.startswith(("RS", "PS")):
            if kty != "RSA":
                raise VerifyError("invalid", why="InvalidAlgorithm")
            public = rsa.RSAPublicNumbers(int.from_bytes(_b64(jwk, "e"), "big"), int.from_bytes(_b64(jwk, "n"), "big")).public_key()
            hash_ = _HASHES[alg[2:]]()
            if alg.startswith("RS"):
                public.verify(signature, signed, padding.PKCS1v15(), hash_)
            else:
                public.verify(signature, signed, padding.PSS(padding.MGF1(_HASHES[alg[2:]]()), hash_.digest_size), hash_)
        elif alg in _CURVES:
            crv, curve, length = _CURVES[alg]
            if kty != "EC" or jwk.get("crv") != crv:
                raise VerifyError("invalid", why="InvalidAlgorithm")
            x, y = int.from_bytes(_b64(jwk, "x"), "big"), int.from_bytes(_b64(jwk, "y"), "big")
            public_ec = ec.EllipticCurvePublicNumbers(x, y, curve).public_key()
            if len(signature) != 2 * length:
                raise InvalidSignature
            r, s = int.from_bytes(signature[:length], "big"), int.from_bytes(signature[length:], "big")
            public_ec.verify(encode_dss_signature(r, s), signed, ec.ECDSA(_HASHES[alg[2:]]()))
        else:
            if kty != "OKP" or jwk.get("crv") != "Ed25519":
                raise VerifyError("invalid", why="InvalidAlgorithm")
            ed25519.Ed25519PublicKey.from_public_bytes(_b64(jwk, "x")).verify(signature, signed)
    except InvalidSignature:
        raise VerifyError("invalid", why="InvalidSignature") from None
    except ValueError as error:
        raise VerifyError("invalid", why=f"the issuer's key is not one of the token's algorithm: {error}") from error
