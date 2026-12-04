"""Why an identity could not be read, refreshed or signed in."""

from __future__ import annotations

from typing import Literal

from .name import Name

__all__ = ["IdentityError", "IdentityErrorKind", "Error"]

IdentityErrorKind = Literal[
    "io",
    "lock",
    "json",
    "missing",
    "http",
    "discovery",
    "issuer",
    "answer",
    "refused",
    "signed_out",
    "expired",
    "held",
    "denied",
    "subject",
    "other_subject",
    "no_refresh_token",
    "no_id_token",
    "no_expiry",
    "too_short",
    "key",
    "rekeyed",
    "unbound",
]
"""Which, as the Rust `identities::Error`'s variants:

- `io`: a folder or a file could not be made, read or written (`path`);
- `lock`: an identity's lock could not be taken;
- `json`: an identity's file is not one this module wrote (`path`);
- `missing`: there is no such identity on this host (`name`);
- `http`: an issuer could not be reached, or its answer read;
- `discovery`: an issuer's discovery document is not the issuer's, or
  lacks what a login needs (`why`);
- `issuer`: the issuer is not an `https` URL, nor an `http` one on a
  loopback host (`issuer`);
- `answer`: an endpoint answered with a body that is neither its answer
  nor a refusal (`url`, `status`, `body`);
- `refused`: the issuer refused (`code`, `description`);
- `signed_out`: the identity's refresh token is no longer good: it
  signs in again (`name`);
- `expired`: the sign-in's device code expired before it was decided;
- `held`: a login that does not wait found the identity's lock held by
  another login or a reader: nothing was asked of the issuer (`name`);
- `denied`: the person denied the sign-in;
- `subject`: the login's answer carried no ID token, or one with no
  `sub`;
- `other_subject`: the login was approved as another identity than the
  one it named: nothing was written (`expected`, `answered`);
- `no_refresh_token`: the login's answer carried no refresh token;
- `no_id_token`: the identity holds no ID token: its issuer's last
  refresh answered none;
- `no_expiry`: an access token came with no `expires_in` and no `exp`,
  or an ID token with no `exp`;
- `too_short`: a token the issuer just issued is good for no longer
  than the time asked (`expires_in`, the seconds it is good for);
- `key`: an identity's key file is not a key this module wrote (`path`,
  `why`);
- `rekeyed`: the identity had no key on this host, or one of a former
  kind -- a P-256 key, from before keys were ML-DSA-87 -- so a new key
  was made; and the refresh token, bound to the key that is gone, is
  spent by no other. The identity must sign in again (`name`);
- `unbound`: the identity's issuer answered an access token that is
  not bound to the identity's key (`name`).
"""


class IdentityError(Exception):
    """What the `Identities` fail with: the Rust `identities::Error`.
    What a kind names is in its own attribute, and `None` in the
    others; the underlying failure, where there is one, is the
    `__cause__`. No token is ever in one."""

    kind: IdentityErrorKind
    path: str | None
    name: Name | None
    why: str | None
    issuer: str | None
    url: str | None
    status: int | None
    body: str | None
    code: str | None
    description: str | None
    expected: Name | None
    answered: Name | None
    expires_in: int | None

    def __init__(
        self,
        kind: IdentityErrorKind,
        *,
        cause: BaseException | None = None,
        path: str | None = None,
        name: Name | None = None,
        why: str | None = None,
        issuer: str | None = None,
        url: str | None = None,
        status: int | None = None,
        body: str | None = None,
        code: str | None = None,
        description: str | None = None,
        expected: Name | None = None,
        answered: Name | None = None,
        expires_in: int | None = None,
    ) -> None:
        self.kind = kind
        self.path = path
        self.name = name
        self.why = why
        self.issuer = issuer
        self.url = url
        self.status = status
        self.body = body
        self.code = code
        self.description = description
        self.expected = expected
        self.answered = answered
        self.expires_in = expires_in
        super().__init__(self._message(str(cause)))
        if cause is not None:
            self.__cause__ = cause

    def _message(self, why: str) -> str:
        """What each says, as the Rust's `Display` says it."""
        match self.kind:
            case "io":
                return f"`{self.path}` could not be used: {why}"
            case "lock":
                return f"an identity's lock could not be taken: {why}"
            case "json":
                return f"`{self.path}` is not an identity: {why}"
            case "missing":
                return f"there is no identity {self.name} on this host"
            case "http":
                return f"the issuer could not be asked: {why}"
            case "discovery":
                return f"the issuer's discovery document is not usable: {self.why}"
            case "issuer":
                return f"`{self.issuer}` is not an https issuer, nor an http one on this host"
            case "answer":
                return f"`{self.url}` answered {self.status} with what is not OAuth: {self.body}"
            case "refused":
                if self.description is None:
                    return f"the issuer refused, `{self.code}`"
                return f"the issuer refused, `{self.code}`: {self.description}"
            case "signed_out":
                return f"the identity {self.name} is signed out; it logs in again"
            case "expired":
                return "the sign-in expired before it was approved"
            case "held":
                return f"{self.name} is held by another login or reader"
            case "denied":
                return "the sign-in was denied"
            case "subject":
                return "the login's answer named no subject"
            case "other_subject":
                return f"the login for {self.expected} was approved as {self.answered}; nothing was written"
            case "no_refresh_token":
                return "the login's answer carried no refresh token"
            case "no_id_token":
                return "the identity holds no ID token, which its issuer's refresh did not answer: sign in again"
            case "no_expiry":
                return "a token came with no expiry"
            case "too_short":
                return f"the issuer's new token is good for {self.expires_in} seconds, no longer than was asked"
            case "key":
                return f"`{self.path}` is not an identity's key: {self.why}"
            case "rekeyed":
                return f"the identity {self.name} has no ML-DSA-87 key on this host (its key was missing or of a former kind, such as P-256), so its refresh token cannot be spent: the identity must sign in again"
            case "unbound":
                return f"the issuer of {self.name} answered an access token that is not bound to the identity's key: it cannot be presented"


Error = IdentityError
"""The Rust module's name for it: `identities`'s `Error`."""
