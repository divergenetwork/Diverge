"""Why an account could not be listed, signed in, or asked as."""

from __future__ import annotations

from typing import Literal

from .account import Account

__all__ = ["AccountError", "AccountErrorKind", "Error"]

AccountErrorKind = Literal[
    "io",
    "lock",
    "json",
    "issuer",
    "http",
    "answer",
    "refused",
    "service",
    "address",
    "subject",
    "missing",
    "signed_out",
    "expired",
    "denied",
    "id",
]
"""Which, as the Rust `identity_diverge_network::Error`'s variants:

- `io`: a folder or a file could not be made, read or written (`path`);
- `lock`: an account's lock could not be taken;
- `json`: an account could not be written as JSON, or its file is not
  one this module wrote;
- `issuer`: the word names no issuer (`named`, and `known`, the ones
  there are);
- `http`: an issuer, or `identity.diverge.network`, could not be
  reached, or its answer read;
- `answer`: an endpoint answered with a body that is neither its answer
  nor a refusal (`url`, `status`, `body`);
- `refused`: the issuer refused (`code`, `description`);
- `service`: `identity.diverge.network` refused (`status`, `code`,
  `description`);
- `address`: where `identity.diverge.network` is, is no URL a request
  can be made to (`address`);
- `subject`: the subject is none of `identity.diverge.network`'s: not
  `<username>.<name>` (`subject`);
- `missing`: there is no such account on this host (`account`);
- `signed_out`: the account's tokens are no longer good at its issuer:
  it signs in again (`account`);
- `expired`: the device code expired before a person decided;
- `denied`: the person denied the sign-in;
- `id`: the issuer's answer named no user, or one whose id cannot name
  a file: nothing was written.
"""


class AccountError(Exception):
    """What the `Accounts` fail with: the Rust
    `identity_diverge_network::Error`. What a kind names is in its own
    attribute, and `None` in the others; the underlying failure, where
    there is one, is the `__cause__`. No token is ever in one."""

    kind: AccountErrorKind
    path: str | None
    named: str | None
    known: tuple[str, ...]
    url: str | None
    status: int | None
    body: str | None
    code: str | None
    description: str | None
    address: str | None
    subject: str | None
    account: Account | None

    def __init__(
        self,
        kind: AccountErrorKind,
        *,
        cause: BaseException | None = None,
        path: str | None = None,
        named: str | None = None,
        known: tuple[str, ...] = (),
        url: str | None = None,
        status: int | None = None,
        body: str | None = None,
        code: str | None = None,
        description: str | None = None,
        address: str | None = None,
        subject: str | None = None,
        account: Account | None = None,
    ) -> None:
        self.kind = kind
        self.path = path
        self.named = named
        self.known = known
        self.url = url
        self.status = status
        self.body = body
        self.code = code
        self.description = description
        self.address = address
        self.subject = subject
        self.account = account
        super().__init__(self._message(str(cause)))
        if cause is not None:
            self.__cause__ = cause

    def _message(self, why: str) -> str:
        """What each says, as the Rust's `Display` says it."""
        match self.kind:
            case "io":
                return f"`{self.path}` could not be used: {why}"
            case "lock":
                return f"an account's lock could not be taken: {why}"
            case "json":
                return f"an account's file could not be written or read: {why}"
            case "issuer":
                return f"`{self.named}` is no issuer: the issuers are {', '.join(self.known)}"
            case "http":
                return f"the request could not be made: {why}"
            case "answer":
                return f"`{self.url}` answered {self.status} with what could not be read: {self.body}"
            case "refused":
                if self.description is None:
                    return f"the issuer refused, `{self.code}`"
                return f"the issuer refused, `{self.code}`: {self.description}"
            case "service":
                if self.description is None:
                    return f"identity.diverge.network refused, {self.status} `{self.code}`"
                return f"identity.diverge.network refused, {self.status} `{self.code}`: {self.description}"
            case "address":
                return f"`{self.address}` is no address identity.diverge.network can be asked at"
            case "subject":
                return f"`{self.subject}` is no subject of identity.diverge.network: one is `<username>.<name>`, split at its first period"
            case "missing":
                return f"there is no account `{self.account}` on this host"
            case "signed_out":
                return f"the account `{self.account}` is signed out at its issuer; it logs in again"
            case "expired":
                return "the sign-in expired before it was approved"
            case "denied":
                return "the sign-in was denied"
            case "id":
                return "the issuer's answer named no user"


Error = AccountError
"""The Rust module's name for it: `identity_diverge_network`'s
`Error`."""
