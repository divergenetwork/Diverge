"""A login waiting for a person."""

from __future__ import annotations

import asyncio
from types import TracebackType
from typing import TYPE_CHECKING

from diverge_sdk import file_lock

from .._claims import now
from .._oauth import Tokens, post
from .._record import Record, write
from ..error import IdentityError
from ..key import Key
from ..name import Name

if TYPE_CHECKING:
    from ..identities import Identities

__all__ = ["Pending"]

_SLOWER = 5
"""The seconds a `slow_down` adds to the interval, as RFC 8628 §3.5
requires."""

_GRANT = "urn:ietf:params:oauth:grant-type:device_code"
"""The grant a device code is spent by, RFC 8628 §3.4."""


class Pending:
    """A login begun: what to show the person, and the device code the
    wait polls with, which is never shown. It holds the identity's lock
    from `Identities.login` on, and lets it go at the end of `wait`,
    however the login ended -- or, for a login abandoned unwaited, at
    `release()` or the end of an `async with` block, where the Rust's
    lets it go on drop."""

    __slots__ = (
        "user_code",
        "verification_uri",
        "verification_uri_complete",
        "expires_in",
        "_identities",
        "_name",
        "_held",
        "_issuer",
        "_client_id",
        "_token_endpoint",
        "_scope",
        "_resource",
        "_key",
        "_device_code",
        "_interval",
        "_expires",
    )

    user_code: str
    """The code the person enters."""
    verification_uri: str
    """Where the person enters it."""
    verification_uri_complete: str | None
    """Where the person need not enter it: the URI with the code in it,
    where the issuer gives one."""
    expires_in: int
    """The seconds the code is good for."""

    def __init__(
        self,
        *,
        user_code: str,
        verification_uri: str,
        verification_uri_complete: str | None,
        expires_in: int,
        identities: Identities,
        name: Name,
        held: file_lock.Held,
        issuer: str,
        client_id: str,
        token_endpoint: str,
        scope: str,
        resource: str | None,
        key: Key,
        device_code: str,
        interval: int,
        expires: int,
    ) -> None:
        """Made by `Identities.login`."""
        self.user_code = user_code
        self.verification_uri = verification_uri
        self.verification_uri_complete = verification_uri_complete
        self.expires_in = expires_in
        self._identities = identities
        self._name = name
        self._held = held
        self._issuer = issuer
        self._client_id = client_id
        self._token_endpoint = token_endpoint
        self._scope = scope
        self._resource = resource
        self._key = key
        self._device_code = device_code
        self._interval = interval
        self._expires = expires

    async def wait(self) -> Name:
        """Poll the token endpoint until the person decides, as RFC 8628
        §3.5 states: every `interval` seconds, five more at each
        `slow_down`, on through `authorization_pending`. An approval as
        the identity named writes it -- replacing one already there --
        under the lock the login holds, and answers its name; an
        approval as another subject is `other_subject`, and nothing is
        written; a denial is `denied`, an expired code `expired`, any
        other refusal `refused`. The lock is let go as this returns, on
        every path."""
        try:
            interval = self._interval
            while True:
                await asyncio.sleep(interval)
                if now() >= self._expires:
                    raise IdentityError("expired")
                form = [("grant_type", _GRANT), ("device_code", self._device_code), ("client_id", self._client_id)]
                answer = await post(self._identities.http, self._token_endpoint, form, self._key, Tokens)
                if answer.answered is not None:
                    return await self._keep(answer.answered)
                refusal = answer.refused
                assert refusal is not None
                match refusal.error:
                    case "authorization_pending":
                        pass
                    case "slow_down":
                        interval += _SLOWER
                    case "expired_token":
                        raise IdentityError("expired")
                    case "access_denied":
                        raise IdentityError("denied")
                    case _:
                        raise IdentityError("refused", code=refusal.error, description=refusal.error_description)
        finally:
            self._held.release()

    def release(self) -> None:
        """Abandon the login unwaited: its lock let go."""
        self._held.release()

    async def __aenter__(self) -> Pending:
        return self

    async def __aexit__(self, kind: type[BaseException] | None, value: BaseException | None, traceback: TracebackType | None) -> None:
        self.release()

    async def _keep(self, tokens: Tokens) -> Name:
        """The identity the approval's tokens are, written under the
        lock the login holds: refused, and nothing written, when they
        are not the identity the login named."""
        record = Record.signed_in(self._issuer, self._client_id, self._token_endpoint, self._scope, self._resource, tokens)
        name = record.name()
        if name != self._name:
            raise IdentityError("other_subject", expected=self._name, answered=name)
        await write(self._identities.paths(name), record)
        return name

    def __repr__(self) -> str:
        return f"Pending({self._name}, user_code={self.user_code!r})"
