"""The accounts at a root, and everything asked as one."""

from __future__ import annotations

import asyncio
import os
from types import TracebackType
from typing import Any

import httpx

from diverge_sdk import file_lock
from diverge_sdk.identities import _files  # pyright: ignore[reportPrivateUsage]

from . import _http, _record, service
from .account import Account, usable
from .error import AccountError
from .info import info
from .issuer import Which, issuer
from .login import begin, now
from .pending import Pending
from .service import RefreshToken, RefreshTokens, Subject, Subjects

__all__ = ["FOLDER", "ISSUER", "SERVICE", "REGISTRY", "CLIENT_ID", "SERVICE_VARIABLE", "Accounts"]

FOLDER = "identity.diverge.network"
"""The folder under the root the accounts are kept in."""

ISSUER = "https://identity.diverge.network"
"""The issuer identifier of `identity.diverge.network`: the `iss` of
every token it signs, exactly, and so what an identity signed in there
has as its issuer. An issuer that is any other string -- this one with
a trailing slash, another deployment's -- is not it."""

SERVICE = ISSUER
"""Where `identity.diverge.network` is: at its issuer identifier."""

REGISTRY = "registry.diverge.network"
"""Diverge's own registry, as an image reference names it: the host,
with no scheme. An account there is the account here: its namespace is
its username, and what it writes as is its issuer's name and the token
`identity.diverge.network` takes of that issuer -- see
`Issuer.presents`."""

CLIENT_ID = "diverge"
"""The one client `identity.diverge.network` has: what a login there
signs in as."""

SERVICE_VARIABLE = "DIVERGE_IDENTITY_URL"
"""The environment variable that says where `identity.diverge.network`
is asked instead: another deployment of it, or one at a desk."""


class Accounts:
    """The accounts at a root, open: the folder, where
    `identity.diverge.network` is, and the HTTP client every request is
    made with, which follows no redirect, names itself `diverge`, and
    sets no deadline.

    Where the Rust client is let go when the last clone drops, this one
    is let go at `aclose()`, or at the end of an `async with` block.
    """

    __slots__ = ("folder", "service", "http")

    folder: str
    """`<root>/identity.diverge.network`."""
    service: str
    """Where `identity.diverge.network` is asked, less any trailing
    slash."""
    http: httpx.AsyncClient
    """The client every request is made with."""

    def __init__(self, folder: str, service: str, http: httpx.AsyncClient) -> None:
        """Made by `open`."""
        self.folder = folder
        self.service = service
        self.http = http

    @staticmethod
    async def open(root: str | os.PathLike[str]) -> Accounts:
        """The accounts under `<root>/identity.diverge.network/`, the
        folder made owner-only where it is absent. The rules:

        1. `identity.diverge.network` is asked at `SERVICE`, or at what
           `SERVICE_VARIABLE` holds where it is set and not empty, less
           any trailing slash.
        2. The HTTP client follows no redirect, so no answer can send a
           request, and the token it carries, elsewhere.
        """
        folder = os.path.join(os.fspath(root), FOLDER)
        try:
            await _files.folder_owned(folder)
        except OSError as error:
            raise AccountError("io", path=folder, cause=error) from error
        address = os.environ.get(SERVICE_VARIABLE) or SERVICE
        return Accounts(folder, address.rstrip("/"), _http.client())

    async def aclose(self) -> None:
        """Let the HTTP client go."""
        await self.http.aclose()

    async def __aenter__(self) -> Accounts:
        return self

    async def __aexit__(self, kind: type[BaseException] | None, value: BaseException | None, traceback: TracebackType | None) -> None:
        await self.aclose()

    def paths(self, account: Account) -> _record.Paths:
        """The files of `account`, under the accounts' folder."""
        return _record.paths(self.folder, account)

    async def holds(self, account: Account) -> bool:
        """Whether `account` is one of the host's: whether it has a file.
        The file is not read, and no lock is taken. An account whose id
        could not name a file has none."""
        if not account.issuer or "." in account.issuer or not usable(account.id):
            return False
        record = self.paths(account).record
        try:
            return await _files.exists(record)
        except OSError as error:
            raise AccountError("io", path=record, cause=error) from error

    async def list(self) -> list[Account]:
        """Every account, by issuer and then id, as the files are named:
        a `<issuer>.<id>.json` whose id is one an account's may be. Any
        other file is passed over, the locks and the staging files among
        them. No file is read, so no token is, and no lock is taken."""
        try:
            names = await _files.entries(self.folder)
        except OSError as error:
            raise AccountError("io", path=self.folder, cause=error) from error
        accounts: list[Account] = []
        for name in names or []:
            if not name.endswith(".json"):
                continue
            stem = name[: -len(".json")]
            if stem.startswith("."):
                continue
            named, dot, id = stem.partition(".")
            if dot and named and usable(id):
                accounts.append(Account(named, id))
        accounts.sort()
        return accounts

    async def token(self, account: Account, which: Which) -> str:
        """`account`'s token, `which` of the two, good to use now: the
        one way a token is had, by every request made as an account --
        see the rules, rules 6 and 7. In order:

        1. **The account is there.** One whose issuer is none is
           `issuer`; one whose id is none, or which has no file, is
           `missing` -- found before any lock is taken, so that asking
           after an account that is not there leaves no lock file
           behind.
        2. **The lock is taken**, waited for while another holds it.
        3. **The file is read**, under the lock.
        4. **A token still good is answered** as it is, and the lock let
           go: see `Tokens.good`.
        5. **Any other is renewed** -- see `Tokens.renew` -- the file
           written, and the lock let go. The lock is let go on every
           path, and nothing is renewed outside it.
        6. **Signed out.** An account with no such token, one whose
           token expired with no refresh token to renew it by, a renewal
           the issuer refuses, and one that answers a token no better,
           are `signed_out`. The file is kept.
        """
        # Rule 1.
        from_issuer = issuer(account.issuer)
        if not usable(account.id):
            raise AccountError("missing", account=account)
        files = self.paths(account)
        try:
            there = await _files.exists(files.record)
        except OSError as error:
            raise AccountError("io", path=files.record, cause=error) from error
        if not there:
            raise AccountError("missing", account=account)
        # Rule 2.
        try:
            held = await file_lock.wait_exclusive(files.lock)
        except file_lock.LockError as error:
            raise AccountError("lock", cause=error) from error
        try:
            # Rule 3.
            record = await _record.read(files)
            if record is None:
                raise AccountError("missing", account=account)
            tokens = record.tokens()
            # Rule 4.
            good = tokens.good(which, now())
            if good is not None:
                return good
            # Rule 5.
            try:
                await tokens.renew(self.http, from_issuer, now())
            except AccountError as error:
                if error.kind == "refused":
                    raise AccountError("signed_out", account=account) from error
                raise
            await _record.write(files, _record.Record(issuer=record.issuer, id=record.id, **tokens.model_dump()))
        finally:
            held.release()
        # Rule 6.
        renewed = tokens.good(which, now())
        if renewed is None:
            raise AccountError("signed_out", account=account)
        return renewed

    async def info(self, account: Account) -> Any:
        """`info`, of `account`: its access token had as every token is
        -- see `token`: under the account's lock, renewed first where it
        has expired, and the lock let go before the issuer is asked. An
        issuer that refuses it is `signed_out`."""
        from_issuer = issuer(account.issuer)
        token = await self.token(account, "access")
        try:
            return await info(self.http, from_issuer, token)
        except AccountError as error:
            if error.kind == "refused":
                raise AccountError("signed_out", account=account) from error
            raise

    async def login(self, name: str) -> Pending:
        """Begin signing in at the issuer named `name` -- see `begin` --
        for an account kept in a file here. The answer carries the user
        code a person enters at the issuer's page; `Pending.wait` ends
        the login. A name that is no issuer's is `issuer`, and nothing is
        asked of anybody. No lock is taken yet: whose account it is, is
        not known until the login ends."""
        return Pending(self, await begin(self.http, issuer(name)))

    async def approve(self, account: Account, user_code: str, name: str) -> str:
        """`approve`, as `account`: its token had from its file."""
        from_issuer = issuer(account.issuer)
        token = await self.token(account, from_issuer.presents)
        return await service.approve(self.http, self.service, from_issuer, token, user_code, name)

    async def username(self, account: Account) -> str | None:
        """`username`, as `account`."""
        from_issuer = issuer(account.issuer)
        token = await self.token(account, from_issuer.presents)
        return await service.username(self.http, self.service, from_issuer, token)

    async def set_username(self, account: Account, username: str) -> str:
        """`set_username`, as `account`."""
        from_issuer = issuer(account.issuer)
        token = await self.token(account, from_issuer.presents)
        return await service.set_username(self.http, self.service, from_issuer, token, username)

    async def username_taken(self, username: str) -> bool:
        """`username_taken`, asked as nobody."""
        return await service.username_taken(self.http, self.service, username)

    async def owner(self, username: str) -> Account | None:
        """The account on this host whose username is `username`, or
        `None` where none's is. Every account is asked its username, at
        once; one its issuer no longer answers for -- see `signed_out`
        -- cannot be asked, and is none's."""
        held = await self.list()
        asked = await asyncio.gather(*(self.username(account) for account in held), return_exceptions=True)
        for account, answer in zip(held, asked):
            if isinstance(answer, BaseException):
                if isinstance(answer, AccountError) and answer.kind == "signed_out":
                    continue
                raise answer
            if answer == username:
                return account
        return None

    async def subjects(self, account: Account) -> list[Subject]:
        """Every subject of `account`'s that is signed in somewhere, by
        name: `GET /subjects`."""
        return service.read_answer(Subjects, await self._send(account, "GET", ["subjects"])).subjects

    async def refresh_tokens(self, account: Account, name: str) -> list[RefreshToken]:
        """Every refresh token of `account`'s subject named `name`, the
        oldest first: `GET /subjects/{name}/refresh-tokens`."""
        return service.read_answer(RefreshTokens, await self._send(account, "GET", ["subjects", name, "refresh-tokens"])).refresh_tokens

    async def end(self, account: Account, name: str, id: str) -> None:
        """End the refresh token `id` of `account`'s subject named
        `name`: `DELETE /subjects/{name}/refresh-tokens/{id}`. One that
        is none of that subject's is `service`, `404 not_found`."""
        await self._send(account, "DELETE", ["subjects", name, "refresh-tokens", id])

    async def _send(self, account: Account, method: str, segments: list[str]) -> tuple[str, int, bytes]:
        """One `request` of `identity.diverge.network`, as `account`: the
        token its issuer has `identity.diverge.network` take, had as
        every token is, the lock let go before the request is made."""
        from_issuer = issuer(account.issuer)
        token = await self.token(account, from_issuer.presents)
        return await service.request(self.http, self.service, from_issuer, token, method, segments)

    def __repr__(self) -> str:
        return f"Accounts({self.folder!r}, service={self.service!r})"
