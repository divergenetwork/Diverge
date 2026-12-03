"""Signing an identity out of the host."""

from __future__ import annotations

from diverge_sdk import file_lock

from . import _files
from .error import IdentityError
from .identities import Identities
from .name import Name

__all__: list[str] = []


async def remove(identities: Identities, name: Name) -> bool:
    """Remove `name`'s file, and its key with it, under its lock; whether
    there was a file. The lock file stays, as every lock file does."""
    paths = identities.paths(name)
    try:
        there = await _files.exists(paths.folder)
    except OSError as error:
        raise IdentityError("io", path=paths.folder, cause=error) from error
    if not there:
        return False
    try:
        held = await file_lock.wait_exclusive(paths.lock)
    except file_lock.LockError as error:
        raise IdentityError("lock", cause=error) from error
    try:
        removed = await _remove(paths.record)
        await _remove(paths.key)
        return removed
    finally:
        held.release()


async def _remove(path: str) -> bool:
    """Remove the file at `path`; whether there was one."""
    try:
        return await _files.remove(path)
    except OSError as error:
        raise IdentityError("io", path=path, cause=error) from error
