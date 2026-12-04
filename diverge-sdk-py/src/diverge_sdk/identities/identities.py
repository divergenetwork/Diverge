"""The identities at a root."""

from __future__ import annotations

import os
from types import TracebackType
from typing import TYPE_CHECKING

import httpx

from . import _files
from .error import IdentityError
from .name import Name, Paths, paths

if TYPE_CHECKING:
    from .key import Key
    from .login.pending import Pending
    from .token import Token

__all__ = ["FOLDER", "Identities"]

FOLDER = "identities"
"""The folder under the root the identities are kept in."""


class Identities:
    """The identities at a root, open: the folder, and the HTTP client
    every login and refresh speaks to an issuer with. The client
    follows no redirect, so no issuer's answer can send a request
    elsewhere, and sets no deadline, as the Rust's sets none.

    Where the Rust client is let go when the last clone drops, this one
    is let go at `aclose()`, or at the end of an `async with` block.
    """

    __slots__ = ("folder", "http")

    folder: str
    """`<root>/identities`."""
    http: httpx.AsyncClient
    """The client every request to an issuer is made with."""

    def __init__(self, folder: str, http: httpx.AsyncClient) -> None:
        """Made by `open`."""
        self.folder = folder
        self.http = http

    @staticmethod
    async def open(root: str | os.PathLike[str]) -> Identities:
        """The identities under `<root>/identities/`, the folder made
        owner-only where it is absent."""
        folder = os.path.join(os.fspath(root), FOLDER)
        await folder_owned(folder)
        return Identities(folder, httpx.AsyncClient(follow_redirects=False, timeout=None))

    async def aclose(self) -> None:
        """Let the HTTP client go."""
        await self.http.aclose()

    async def __aenter__(self) -> Identities:
        return self

    async def __aexit__(self, kind: type[BaseException] | None, value: BaseException | None, traceback: TracebackType | None) -> None:
        await self.aclose()

    def paths(self, name: Name) -> Paths:
        """The files of `name`, under the identities' folder."""
        return paths(self.folder, name)

    async def access_token(self, name: Name, valid_for: float) -> Token:
        """`name`'s access token, good for longer than `valid_for`
        seconds from now, and bound to the identity's key on this host:
        the one presented -- see the rules, rule 4."""
        from ._fresh import presentation

        return (await presentation(self, name, valid_for))[0]

    async def id_token(self, name: Name, valid_for: float) -> Token:
        """`name`'s ID token, good for longer than `valid_for` seconds
        from now, as `access_token` is. An identity whose issuer
        answered no ID token at its last refresh, nor at its login, is
        `no_id_token`. It says who the identity is, to this host, and is
        presented to nobody."""
        from ._fresh import id_token

        return await id_token(self, name, valid_for)

    async def presentation(self, name: Name, valid_for: float) -> tuple[Token, Key]:
        """What `name` presents in a handshake: its access token, good
        for longer than `valid_for` seconds from now, and the key that
        token is bound to -- read together, under the identity's lock,
        so that the one is the other's. The rules:

        1. **The key first.** The identity's key is read, and made where
           it has none -- see `Key`, rule 2.
        2. **A token of another key is no token.** An access token held
           that is bound to another key, or to none -- one from before
           the identity had a key -- is refreshed, whatever its expiry.
        3. **An issuer that binds no key cannot be presented.** A
           refresh whose access token is still not bound to the key --
           it is no JWT, or carries no `cnf.jkt`, or another's -- is
           `unbound`: no Diverge program takes a token bound to no key.
        """
        from ._fresh import presentation

        return await presentation(self, name, valid_for)

    async def list(self) -> list[Name]:
        """Every identity, by issuer and then subject, as the folders
        and the files are named: a folder or a `.json` file whose name
        the encoding did not make is passed over, and so are the locks
        and the staging files. No token is read."""
        from ._list import list_names

        return await list_names(self)

    async def remove(self, name: Name) -> bool:
        """Remove `name`'s file, and its key with it, under its lock.
        The answer is whether there was a file. The lock file stays, as
        every lock file does, and the issuer is not told: its refresh
        token simply goes unused."""
        from ._remove import remove

        return await remove(self, name)

    async def login(self, name: Name, client_id: str, scope: str, resource: str | None) -> Pending:
        """Begin signing `name` in as the public client `client_id`,
        asking for `scope` -- `openid` and `offline_access` added where
        it lacks them -- and, where given, for an access token for
        `resource`. The identity's lock is taken first, waiting while
        another holds it, and held by the `Pending` until the login
        ends, however it ends: a failure here lets it go at once. The
        answer carries the user code a person enters at the
        verification URI; `Pending.wait` ends the login. See the rules,
        rule 6."""
        from .login._device import login

        return await login(self, name, client_id, scope, resource)

    async def try_login(self, name: Name, client_id: str, scope: str, resource: str | None) -> Pending:
        """`login`, the lock taken only if nobody holds it: `held` at
        once if another login or a reader of the identity holds it, and
        nothing asked of the issuer."""
        from .login._device import try_login

        return await try_login(self, name, client_id, scope, resource)

    def __repr__(self) -> str:
        return f"Identities({self.folder!r})"


async def folder_owned(folder: str) -> None:
    """Make `folder`, and those above it, where absent: owner-only on
    Unix."""
    try:
        await _files.folder_owned(folder)
    except OSError as error:
        raise IdentityError("io", path=folder, cause=error) from error
