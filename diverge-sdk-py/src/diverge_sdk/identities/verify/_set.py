"""An issuer's key set, as it is read."""

from __future__ import annotations

from pydantic import ConfigDict, Field

from diverge_sdk._model import Model
from diverge_sdk.wire.frame.auth import PUBLIC_KEY_LEN

from .. import _base64url

__all__: list[str] = []


class Jwk(Model):
    """One key of a set, as far as it is read."""

    model_config = ConfigDict(strict=True)

    kid: str | None = None
    """`kid`: the key's id, which a token's header names."""
    kty: str = ""
    """`kty`: the key type, `AKP` for an ML-DSA-87 key, RFC 9964."""
    alg: str | None = None
    """`alg`: the algorithm the key is for, `ML-DSA-87`."""
    public: str | None = Field(default=None, alias="pub")
    """`pub`: the public key, as unpadded base64url."""

    def ml_dsa_87(self) -> bytes | None:
        """The ML-DSA-87 public key this is, RFC 9964: `kty` `AKP`, `alg`
        `ML-DSA-87`, and a `pub` of `PUBLIC_KEY_LEN` bytes as unpadded
        base64url. `None` for any other key."""
        if self.kty != "AKP" or self.alg != "ML-DSA-87" or self.public is None:
            return None
        key = _base64url.decode(self.public, False)
        return key if key is not None and len(key) == PUBLIC_KEY_LEN else None


class KeySet(Model):
    """An issuer's JSON Web Key Set, RFC 7517 5: its keys, each read as
    far as a check needs it. A key of any kind is read, so that a set
    that also publishes keys of other kinds is a set; only an ML-DSA-87
    key checks a token here."""

    model_config = ConfigDict(strict=True)

    keys: list[Jwk] = Field(default_factory=list[Jwk])
    """The keys."""

    def find(self, kid: str) -> Jwk | None:
        """The key whose `kid` is `kid`, where the set holds one."""
        for key in self.keys:
            if key.kid == kid:
                return key
        return None
