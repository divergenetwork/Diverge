"""The cache, and verifying a token by it."""

from __future__ import annotations

import asyncio
import json
import time
from collections.abc import Callable
from typing import Any

import httpx

from diverge_sdk.wire.frame.auth import SIGNATURE_LEN
from diverge_sdk.wire.handshake import transcript

from .. import _base64url
from .._claims import Confirmation, claims, is_i64, now
from ._entry import Entry
from ._fetch import fetch
from .error import VerifyError
from .verified import Verified

__all__ = ["KeySets"]

_ALG = "ML-DSA-87"
"""The one algorithm a key set checks -- rule 2."""

_LEEWAY = 60
"""The leeway, in seconds, `exp` is checked with."""


def _json(segment: str) -> Any:
    """The JSON `segment` is as unpadded base64url, or `None` where it is
    not."""
    data = _base64url.decode(segment, False)
    if data is None:
        return None
    try:
        return json.loads(data.decode("utf-8"))
    except ValueError:
        return None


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
        # Rule 2: three parts, the header JSON.
        parts = token.split(".")
        if len(parts) != 3:
            raise VerifyError("malformed")
        header_part, payload_part, signature_part = parts
        header = _json(header_part)
        if not isinstance(header, dict):
            raise VerifyError("malformed")
        fields: dict[str, Any] = header  # pyright: ignore[reportUnknownVariableType]
        alg, kid = fields.get("alg"), fields.get("kid")
        if not isinstance(alg, str) or not (kid is None or isinstance(kid, str)):
            raise VerifyError("malformed")
        if alg != _ALG:
            raise VerifyError("algorithm", alg=alg)
        if kid is None:
            raise VerifyError("malformed")
        # Rules 3 to 6.
        entry = await self._keys(issuer, kid)
        jwk = entry.find(kid)
        if jwk is None:
            raise VerifyError("unknown_key", issuer=issuer, kid=kid)
        # Rule 7.
        key = jwk.ml_dsa_87()
        if key is None:
            raise VerifyError("invalid", why=f"the key `{kid}` is not an ML-DSA-87 key")
        signature = _base64url.decode(signature_part, False)
        if signature is None or len(signature) != SIGNATURE_LEN:
            raise VerifyError("invalid", why="the signature is not an ML-DSA-87 signature as base64url")
        if not transcript.verify(key, f"{header_part}.{payload_part}".encode("utf-8"), signature):
            raise VerifyError("invalid", why="the signature is not the key's")
        payload = _base64url.decode(payload_part, False)
        if payload is None:
            raise VerifyError("invalid", why="the payload is not base64url")
        checked = _checked(payload)
        if checked.iss != issuer:
            raise VerifyError("invalid", why=f"the issuer `{checked.iss}` is not `{issuer}`")
        if checked.exp < now() - _LEEWAY:
            raise VerifyError("invalid", why="the token has expired")
        if audience is not None:
            if checked.aud is None:
                raise VerifyError("invalid", why="the token has no audience")
            if audience not in checked.aud:
                raise VerifyError("invalid", why=f"the audience does not hold `{audience}`")
        # Rule 8.
        thumbprint = checked.cnf.thumbprint() if checked.cnf is not None else None
        if thumbprint is None:
            raise VerifyError("unbound")
        return Verified(issuer=checked.iss, subject=checked.sub, expires=checked.exp, thumbprint=thumbprint)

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


class _Checked:
    """The claims a verified token is answered by, and checked by:
    `iss`, `sub` and `exp`, required; `aud`, one audience or several;
    and `cnf`."""

    __slots__ = ("iss", "sub", "exp", "aud", "cnf")

    def __init__(self, iss: str, sub: str, exp: int, aud: tuple[str, ...] | None, cnf: Confirmation | None) -> None:
        self.iss = iss
        self.sub = sub
        self.exp = exp
        self.aud = aud
        self.cnf = cnf


def _checked(payload: bytes) -> _Checked:
    """The claims `payload` holds, each of its type -- rule 7: `iss` and
    `sub` text, `exp` an integer, `aud` absent, null, text or an array of
    text, and `cnf` absent, null, or an object whose `jkt` is absent,
    null or text. Any other is `invalid`."""

    def wrong(why: str) -> VerifyError:
        return VerifyError("invalid", why=f"the claims are not those required: {why}")

    try:
        read: Any = json.loads(payload.decode("utf-8"))
    except ValueError as error:
        raise wrong(str(error)) from None
    if not isinstance(read, dict):
        raise wrong("they are not a JSON object")
    fields: dict[str, Any] = read  # pyright: ignore[reportUnknownVariableType]
    for required in ("iss", "sub", "exp"):
        if required not in fields:
            raise wrong(f"missing field `{required}`")
    iss, sub, exp, aud, cnf = fields["iss"], fields["sub"], fields["exp"], fields.get("aud"), fields.get("cnf")
    if not isinstance(iss, str) or not isinstance(sub, str):
        raise wrong("`iss` and `sub` are text")
    if not is_i64(exp):
        raise wrong("`exp` is an integer")
    audiences: tuple[str, ...] | None
    if aud is None:
        audiences = None
    elif isinstance(aud, str):
        audiences = (aud,)
    elif isinstance(aud, list) and all(isinstance(one, str) for one in aud):  # pyright: ignore[reportUnknownVariableType]
        audiences = tuple(str(one) for one in aud)  # pyright: ignore[reportUnknownArgumentType, reportUnknownVariableType]
    else:
        raise wrong("`aud` is text, or an array of text")
    confirmation: Confirmation | None = None
    if cnf is not None:
        if not isinstance(cnf, dict):
            raise wrong("`cnf` is an object")
        jkt = cnf.get("jkt")  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
        if jkt is not None and not isinstance(jkt, str):
            raise wrong("`cnf.jkt` is text")
        confirmation = Confirmation(jkt)
    return _Checked(iss, sub, exp, audiences, confirmation)
