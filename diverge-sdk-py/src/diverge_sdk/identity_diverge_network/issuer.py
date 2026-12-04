"""The issuers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from .error import AccountError

__all__ = ["Asked", "Who", "Which", "Issuer", "ISSUERS", "issuer"]


@dataclass(frozen=True)
class Asked:
    """How a user is learned by asking: a `GET` of `url` with the access
    token as its bearer answers a JSON object whose `id` -- a number, or
    text -- is the user's."""

    url: str


Who = Asked | Literal["id_token"]
"""How the user a login signed in is learned: `Asked`, or `id_token`,
read from the `sub` of the ID token the token endpoint answered."""

Which = Literal["access", "id"]
"""Which of an account's tokens: the access token, or the ID token."""


@dataclass(frozen=True)
class Issuer:
    """An issuer of accounts' own sign-ins -- GitHub, Google -- as
    `identity.diverge.network` is a client of it: everything this module
    needs of it, and nothing else -- see the rules, rule 1."""

    name: str
    """The issuer's name: the word it is asked for by, and the first part
    of every account of its."""
    client_id: str
    """The client `identity.diverge.network` is at the issuer: the one
    an account's tokens must be issued to."""
    client_secret: str | None
    """That client's secret, where the issuer asks for one to spend a
    device code. One that is here is one the issuer itself does not hold
    to be a secret: it is in every copy of this package."""
    device_endpoint: str
    """Where a device code is asked for, RFC 8628 §3.1."""
    token_endpoint: str
    """Where it is spent, RFC 8628 §3.4, and a refresh token after it."""
    scope: str
    """The scope asked for: what has the issuer say who the user is, and
    what `Accounts.info` reads of them."""
    who: Who
    """How the user is learned."""
    info_endpoint: str
    """Where the user's own details are read: a `GET` with the access
    token as its bearer answers a JSON object, which is the issuer's own
    and differs from one issuer to the next."""
    presents: Which
    """Which of the account's tokens `identity.diverge.network` takes as
    the account: the one it can tell was issued to its own client."""


ISSUERS: tuple[Issuer, ...] = (
    # GitHub: an OAuth app, the device flow switched on. No scope: who
    # the user is, and what GitHub shows of anyone, needs none. Its
    # token names nobody, so GitHub is asked -- by this module who the
    # user is, and by identity.diverge.network whether the token is its
    # client's.
    Issuer(
        name="github",
        client_id="Ov23lij4pJSNsCRscWua",
        client_secret=None,
        device_endpoint="https://github.com/login/device/code",
        token_endpoint="https://github.com/login/oauth/access_token",
        scope="",
        who=Asked("https://api.github.com/user"),
        info_endpoint="https://api.github.com/user",
        presents="access",
    ),
    # Google: a client of the kind for TVs and limited-input devices,
    # the one kind with a device flow -- which asks for the client's
    # secret, and which Google does not hold to be one. `openid` has the
    # token endpoint answer an ID token, which names the user and the
    # client it was issued to, and so is what is presented; `email` and
    # `profile` are what the user's details are.
    Issuer(
        name="google",
        client_id="562291546590-t128jl54jlfqo70kj9otoqspnnsjqo69.apps.googleusercontent.com",
        client_secret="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",
        device_endpoint="https://oauth2.googleapis.com/device/code",
        token_endpoint="https://oauth2.googleapis.com/token",
        scope="openid email profile",
        who="id_token",
        info_endpoint="https://openidconnect.googleapis.com/v1/userinfo",
        presents="id",
    ),
)
"""Every issuer there is. One more is one more entry here."""


def issuer(name: str) -> Issuer:
    """The issuer named `name`, exactly, or `issuer` with the names there
    are."""
    for each in ISSUERS:
        if each.name == name:
            return each
    raise AccountError("issuer", named=name, known=tuple(each.name for each in ISSUERS))
