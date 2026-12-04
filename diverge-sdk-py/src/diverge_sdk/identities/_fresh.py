"""A token, good for as long as asked."""

from __future__ import annotations

from collections.abc import Callable

from diverge_sdk import file_lock

from . import _files, key as _key
from ._claims import now, saturating
from ._record import Record, read, write
from ._refresh import refresh
from .error import IdentityError
from .identities import Identities
from .key import Key
from .name import Name
from .token import Token

__all__: list[str] = []


async def id_token(identities: Identities, name: Name, valid_for: float) -> Token:
    """`name`'s ID token, good for longer than `valid_for` seconds."""
    return (await _fresh(identities, name, valid_for, Record.id, False))[0]


async def presentation(identities: Identities, name: Name, valid_for: float) -> tuple[Token, Key]:
    """`name`'s access token and key, as `Identities.presentation`
    says."""
    return await _fresh(identities, name, valid_for, Record.access, True)


async def _fresh(identities: Identities, name: Name, valid_for: float, pick: Callable[[Record], Token | None], bound: bool) -> tuple[Token, Key]:
    """The token `pick` takes from `name`'s record, and the identity's
    key, the token refreshed first when it is good for no longer than
    `valid_for` seconds -- or, where `bound` is set, when the access
    token held is not bound to the key. In order, as the Rust's:

    1. The identity's folder is there, else `missing`, before any lock
       is taken.
    2. The lock is taken, waited for while another holds it.
    3. The file is read under it, else `missing`; the key read, and
       made where there is none.
    4. A token good for longer than asked -- and, where `bound`, bound
       to the key -- is answered, and the lock let go.
    5. Else the refresh token is spent, once, the file written, and the
       lock let go; the lock is let go on every path, failures among
       them, and nothing is refreshed outside it.
    6. The new token: none is `no_id_token`; one not bound to the key,
       where `bound`, is `unbound`; one good for no longer than asked
       is `too_short`.
    7. A new key signs in again. Where the key was made now -- there was
       none, or one of a former kind, see `Key`, rule 4 -- a refresh the
       issuer refuses (`signed_out` or `refused`), or whose access token
       is not bound to the new key, is `rekeyed`: the refresh token is
       bound to the key that is gone.
    """
    paths = identities.paths(name)
    try:
        there = await _files.exists(paths.folder)
    except OSError as error:
        raise IdentityError("io", path=paths.folder, cause=error) from error
    if not there:
        raise IdentityError("missing", name=name)
    try:
        held = await file_lock.wait_exclusive(paths.lock)
    except file_lock.LockError as error:
        raise IdentityError("lock", cause=error) from error
    until = saturating(now() + int(valid_for))
    try:
        record = await read(paths)
        if record is None:
            raise IdentityError("missing", name=name)
        key, made = await _key.ensure(paths)
        thumbprint = key.thumbprint()
        if not bound or record.bound(thumbprint):
            token = pick(record)
            if token is not None and token.expires > until:
                return token, key
        try:
            await refresh(identities.http, record, key)
        except IdentityError as error:
            # Rule 7: the refresh token is bound to the key that is gone.
            if made and error.kind in ("signed_out", "refused"):
                raise IdentityError("rekeyed", name=name) from error
            raise
        await write(paths, record)
    finally:
        held.release()
    token = pick(record)
    if token is None:
        raise IdentityError("no_id_token")
    if bound and not record.bound(thumbprint):
        raise IdentityError("rekeyed" if made else "unbound", name=name)
    if token.expires <= until:
        raise IdentityError("too_short", expires_in=saturating(token.expires - now()))
    return token, key
