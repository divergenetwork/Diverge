"""Why a token is not accepted."""

from __future__ import annotations

from typing import Literal

__all__ = ["VerifyError", "VerifyErrorKind"]

VerifyErrorKind = Literal["malformed", "untrusted", "algorithm", "unknown_key", "fetch", "invalid", "unbound"]
"""Which, as the Rust `VerifyError`'s variants:

- `malformed`: the token is not a JWT with an `iss` and a header
  naming a `kid`;
- `untrusted`: the token's issuer is not one the caller trusts
  (`issuer`);
- `algorithm`: the token's `alg` is not one a key set checks (`alg`);
- `unknown_key`: the issuer's key set holds no key of the token's
  `kid` (`issuer`, `kid`);
- `fetch`: the issuer's key set could not be fetched (`why`);
- `invalid`: the key, the signature or a claim did not check (`why`);
- `unbound`: the token is bound to no key: it has no `cnf` claim whose
  `jkt` is a thumbprint, so nobody can prove it is theirs.
"""


class VerifyError(Exception):
    """What `KeySets.verify` fails with."""

    kind: VerifyErrorKind
    issuer: str | None
    alg: str | None
    kid: str | None
    why: str | None

    def __init__(
        self,
        kind: VerifyErrorKind,
        *,
        issuer: str | None = None,
        alg: str | None = None,
        kid: str | None = None,
        why: str | None = None,
    ) -> None:
        self.kind = kind
        self.issuer = issuer
        self.alg = alg
        self.kid = kid
        self.why = why
        super().__init__(self._message())

    def _message(self) -> str:
        """What each says, as the Rust's `Display` says it."""
        match self.kind:
            case "malformed":
                return "the token is not a JWT with an issuer and a key id"
            case "untrusted":
                return f"the issuer `{self.issuer}` is not trusted"
            case "algorithm":
                return f"the algorithm {self.alg} is not one a key set checks"
            case "unknown_key":
                return f"`{self.issuer}` has no key `{self.kid}`"
            case "fetch":
                return f"the issuer's keys could not be fetched: {self.why}"
            case "invalid":
                return f"the token does not check: {self.why}"
            case "unbound":
                return "the token is bound to no key its presenter could prove"
