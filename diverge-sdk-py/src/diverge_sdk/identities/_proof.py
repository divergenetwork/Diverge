"""The proof a token request carries that its sender holds a key."""

from __future__ import annotations

import json
import secrets

from . import _base64url
from ._claims import now
from .key import Key

__all__: list[str] = []

HEADER = "DPoP"
"""The header a proof is carried in, RFC 9449 §4.1."""

NONCE = "DPoP-Nonce"
"""The header an issuer answers the nonce it wants in, RFC 9449 §8."""

ALG = "ES256"
"""The algorithm every proof here is signed with, as an issuer names it
in `dpop_signing_alg_values_supported`: ECDSA over P-256 with
SHA-256."""


def proof(key: Key, url: str, nonce: str | None) -> str:
    """A proof of possession for one `POST` to `url`, RFC 9449 §4.2 --
    DPoP -- signed with `key`, as the Rust makes one:

    1. **The header.** `typ` is `dpop+jwt`, `alg` is `ES256`, and `jwk`
       is the key's public half.
    2. **The claims.** `jti`, sixteen random bytes as unpadded
       base64url, new for every proof; `htm`, `POST`; `htu`, `url`;
       `iat`, now; and `nonce` where the issuer asked for one -- in the
       order serde_json's map writes them, by name.
    3. **The signature.** A JWS in the compact form, RFC 7515 §3.1, the
       signature the 32 bytes of `r` then the 32 bytes of `s`, as
       unpadded base64url.
    4. **One request each.** A request made again is made with a new
       proof.
    """
    header = f'{{"typ":"dpop+jwt","alg":"{ALG}","jwk":{key.jwk()}}}'
    claims: dict[str, str | int] = {"jti": _base64url.encode(secrets.token_bytes(16)), "htm": "POST", "htu": url, "iat": now()}
    if nonce is not None:
        claims["nonce"] = nonce
    body = json.dumps(claims, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    signed = f"{_base64url.encode(header.encode('utf-8'))}.{_base64url.encode(body.encode('utf-8'))}"
    signature = key._sign(signed.encode("ascii"))  # pyright: ignore[reportPrivateUsage]
    return f"{signed}.{_base64url.encode(signature)}"
