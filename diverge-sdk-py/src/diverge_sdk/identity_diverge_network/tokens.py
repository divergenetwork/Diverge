"""An account's tokens, and keeping them good."""

from __future__ import annotations

import httpx
from pydantic import ConfigDict, Field

from diverge_sdk._model import Model

from ._answered import Answered
from ._device import post
from ._who import claims
from .error import AccountError
from .issuer import Issuer, Which

__all__ = ["EARLY", "Tokens"]

EARLY = 60
"""The seconds before its expiry a token is renewed at: one that would
end while the request it is for is on its way is not used."""

_I64 = (-(1 << 63), (1 << 63) - 1)


class Tokens(Model):
    """What an account's issuer answered its login, and every renewal
    since, with: the account itself, wherever it is kept. This module
    keeps one in a file -- see `Accounts`; a program with a store of
    its own keeps one there, and has it kept good by the same two
    methods, `good` and `renew`, under whatever lock its store has.

    Its repr says which of the tokens there are, and never what they
    are. Its JSON form is the Rust's: every member written, an absent
    one `null`.
    """

    model_config = ConfigDict(strict=True)

    access_token: str | None = None
    """The access token."""
    access_expires: int | None = Field(default=None, ge=_I64[0], le=_I64[1])
    """When the access token expires, in seconds since the Unix epoch,
    where the issuer said; one that does not expire has none."""
    refresh_token: str | None = None
    """The refresh token, where the issuer answered one."""
    id_token: str | None = None
    """The ID token, where the issuer answered one."""

    def __repr__(self) -> str:
        return (
            f"Tokens(access_token={self.access_token is not None}, access_expires={self.access_expires!r}, "
            f"refresh_token={self.refresh_token is not None}, id_token={self.id_token is not None})"
        )

    def __str__(self) -> str:
        return repr(self)

    def good(self, which: Which, now: int) -> str | None:
        """The token, `which` of the two, where there is one good for
        longer than `EARLY` from `now`. The rules:

        1. **The access token** expires when the issuer said it would;
           one the issuer gave no expiry -- GitHub's -- does not expire.
        2. **The ID token** expires at its own `exp`, read from it; one
           with none is not good.
        """
        bound = min(now + EARLY, _I64[1])
        if which == "access":
            if self.access_token is None:
                return None
            return self.access_token if self.access_expires is None or self.access_expires > bound else None
        if self.id_token is None:
            return None
        read = claims(self.id_token)
        exp = read.get("exp") if read is not None else None
        if not isinstance(exp, int) or isinstance(exp, bool) or not _I64[0] <= exp <= _I64[1]:
            return None
        return self.id_token if exp > bound else None

    async def renew(self, http: httpx.AsyncClient, issuer: Issuer, now: int) -> None:
        """Renew the tokens at `issuer`, at `now`: the refresh token
        spent at the issuer's token endpoint, RFC 6749 §6, as the client
        `identity.diverge.network` is there, and what was answered taken
        in -- the access token and its expiry, and the ID token and the
        refresh token where the issuer answered new ones.

        Tokens with no refresh token, and an answer with no access
        token, are a refusal -- `refused` -- as the issuer's own is: the
        account is signed out there, and signs in again. Nothing is
        written here: the caller holds whatever lock its store has, and
        keeps what this leaves.
        """
        if self.refresh_token is None:
            raise AccountError("refused", code="no_refresh_token")
        form = [("grant_type", "refresh_token"), ("refresh_token", self.refresh_token), ("client_id", issuer.client_id)]
        if issuer.client_secret is not None:
            form.append(("client_secret", issuer.client_secret))
        answer = await post(http, issuer.token_endpoint, form, Answered)
        answered = answer.answered
        if answered is None:
            raise AccountError("refused", code=answer.code, description=answer.description)
        if answered.access_token is None:
            raise AccountError("refused", code="no_access_token")
        self.access_token = answered.access_token
        self.access_expires = None if answered.expires_in is None else min(now + answered.expires_in, _I64[1])
        if answered.id_token is not None:
            self.id_token = answered.id_token
        if answered.refresh_token is not None:
            self.refresh_token = answered.refresh_token
