"""Asking an issuer for a device code, and waiting on it."""

from __future__ import annotations

import asyncio
import time

import httpx
from pydantic import AliasChoices, ConfigDict, Field

from diverge_sdk._model import Model

from ._answered import Answered
from ._device import post
from ._who import who
from .error import AccountError
from .issuer import Issuer
from .tokens import Tokens

__all__ = ["Device", "begin"]

_INTERVAL = 5
"""The interval RFC 8628 §3.2 has a client poll at when the issuer names
none."""

_SLOWER = 5
"""The seconds a `slow_down` adds to the interval, as RFC 8628 §3.5
requires."""

_GRANT = "urn:ietf:params:oauth:grant-type:device_code"
"""The grant a device code is spent by, RFC 8628 §3.4."""

_U64 = (1 << 64) - 1
_I64 = (1 << 63) - 1


class _DeviceCode(Model):
    """The device authorization endpoint's answer, RFC 8628 §3.2 -- and
    Google's, which names the page `verification_url`. Its repr shows no
    device code."""

    model_config = ConfigDict(strict=True)

    device_code: str = Field(repr=False)
    user_code: str
    verification_uri: str = Field(validation_alias=AliasChoices("verification_uri", "verification_url"))
    verification_uri_complete: str | None = None
    expires_in: int = Field(ge=0, le=_U64)
    interval: int | None = Field(default=None, ge=0, le=_U64)


def now() -> int:
    """Now, in seconds since the Unix epoch."""
    return int(time.time())


class Device:
    """A login begun at an issuer: what to show the person, and the
    device code the wait polls with, which is never shown. It is tied to
    no store: `wait` answers whose account the login is and its tokens,
    for whoever began it to keep."""

    __slots__ = ("user_code", "verification_uri", "verification_uri_complete", "expires_in", "_issuer", "_device_code", "_interval", "_expires")

    user_code: str
    """The code the person enters."""
    verification_uri: str
    """Where the person enters it: the issuer's own page."""
    verification_uri_complete: str | None
    """Where the person need not enter it: the page with the code in it,
    where the issuer gives one."""
    expires_in: int
    """The seconds the code is good for."""

    def __init__(self, *, user_code: str, verification_uri: str, verification_uri_complete: str | None, expires_in: int, issuer: Issuer, device_code: str, interval: int, expires: int) -> None:
        """Made by `begin`."""
        self.user_code = user_code
        self.verification_uri = verification_uri
        self.verification_uri_complete = verification_uri_complete
        self.expires_in = expires_in
        self._issuer = issuer
        self._device_code = device_code
        self._interval = interval
        self._expires = expires

    def issuer(self) -> Issuer:
        """The issuer the login is at."""
        return self._issuer

    async def wait(self, http: httpx.AsyncClient) -> tuple[str, Tokens]:
        """Poll the token endpoint until the person decides, as RFC 8628
        §3.5 states: every `interval` seconds, five more at each
        `slow_down`, on through `authorization_pending`. An approval has
        the issuer say who signed in -- see the rules, rule 3 -- and the
        answer is that user's id at the issuer, and the tokens the
        account is. A denial is `denied`, an expired code `expired`, any
        other refusal `refused`. Nothing is written here."""
        interval = self._interval
        while True:
            await asyncio.sleep(interval)
            if now() >= self._expires:
                raise AccountError("expired")
            form = [("grant_type", _GRANT), ("device_code", self._device_code), ("client_id", self._issuer.client_id)]
            if self._issuer.client_secret is not None:
                form.append(("client_secret", self._issuer.client_secret))
            answer = await post(http, self._issuer.token_endpoint, form, Answered)
            answered = answer.answered
            if answered is not None:
                id = await who(http, self._issuer.who, answered)
                tokens = Tokens(
                    access_token=answered.access_token,
                    access_expires=None if answered.expires_in is None else min(now() + answered.expires_in, _I64),
                    refresh_token=answered.refresh_token,
                    id_token=answered.id_token,
                )
                return id, tokens
            match answer.code:
                case "authorization_pending":
                    pass
                case "slow_down":
                    interval += _SLOWER
                case "expired_token":
                    raise AccountError("expired")
                case "access_denied":
                    raise AccountError("denied")
                case _:
                    raise AccountError("refused", code=answer.code, description=answer.description)

    def __repr__(self) -> str:
        return f"Device({self._issuer.name!r}, user_code={self.user_code!r})"


async def begin(http: httpx.AsyncClient, issuer: Issuer) -> Device:
    """Begin signing in at `issuer` -- see the rules, rule 2: a device
    code asked for, as the client `identity.diverge.network` is there,
    with the issuer's scope. The answer carries the user code a person
    enters at the issuer's page; `Device.wait` ends the login."""
    answer = await post(http, issuer.device_endpoint, [("client_id", issuer.client_id), ("scope", issuer.scope)], _DeviceCode)
    code = answer.answered
    if code is None:
        raise AccountError("refused", code=answer.code, description=answer.description)
    return Device(
        user_code=code.user_code,
        verification_uri=code.verification_uri,
        verification_uri_complete=code.verification_uri_complete,
        expires_in=code.expires_in,
        issuer=issuer,
        device_code=code.device_code,
        interval=code.interval if code.interval is not None else _INTERVAL,
        expires=min(now() + code.expires_in, _I64),
    )
