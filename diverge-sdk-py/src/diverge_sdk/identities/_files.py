"""The owner-only folders and whole writes every identity and account
file is kept by, as the Rust keeps them:

1. **Folders** are made where absent, each one made -- the folder and
   any above it -- `0700` on Unix, as Rust's recursive `DirBuilder`
   with a mode makes them; on Windows they take the user profile's ACL.
2. **A file is written whole** to a staging file beside it -- opened
   for writing, created, truncated, `0600` on Unix -- synced, closed,
   and renamed over the file, so a reader finds the old file or the
   new one and never a part of either.
3. **Off the event loop.** Every call is made on a worker thread, as
   tokio's file calls are made on its blocking pool.
"""

from __future__ import annotations

import asyncio
import os
from collections.abc import Callable

__all__: list[str] = []


def _make(folder: str) -> None:
    """Rule 1, on the calling thread."""
    missing: list[str] = []
    at = os.path.abspath(folder)
    while not os.path.isdir(at):
        missing.append(at)
        parent = os.path.dirname(at)
        if parent == at:
            break
        at = parent
    for each in reversed(missing):
        try:
            os.mkdir(each, 0o700)
        except FileExistsError:
            if not os.path.isdir(each):
                raise


async def folder_owned(folder: str) -> None:
    """Make `folder`, and those above it, where absent: owner-only on
    Unix. Raises `OSError`."""
    await asyncio.to_thread(_make, folder)


def _stage(staging: str, data: bytes) -> None:
    """Rule 2's staging file, written, synced and closed."""
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_BINARY", 0)
    fd = os.open(staging, flags, 0o600)
    try:
        view = memoryview(data)
        while view:
            view = view[os.write(fd, view) :]
        os.fsync(fd)
    finally:
        os.close(fd)


async def write_whole(staging: str, target: str, data: bytes, failed: Callable[[str, OSError], Exception]) -> None:
    """`data` written to `target` as rule 2 says. A failure is
    `failed(path, error)`: the staging file's path where it could not
    be written, the target's where the rename failed."""
    try:
        await asyncio.to_thread(_stage, staging, data)
    except OSError as error:
        raise failed(staging, error) from error
    try:
        await asyncio.to_thread(os.replace, staging, target)
    except OSError as error:
        raise failed(target, error) from error


async def read(path: str) -> bytes | None:
    """The bytes at `path`, or `None` where there is no such file.
    Raises `OSError`."""

    def run() -> bytes | None:
        try:
            with open(path, "rb") as file:
                return file.read()
        except FileNotFoundError:
            return None

    return await asyncio.to_thread(run)


async def exists(path: str) -> bool:
    """Whether anything is at `path`, as `metadata` answers it. Raises
    `OSError` for any failure but its absence."""

    def run() -> bool:
        try:
            os.stat(path)
        except FileNotFoundError:
            return False
        return True

    return await asyncio.to_thread(run)


async def remove(path: str) -> bool:
    """Remove the file at `path`; whether there was one. Raises
    `OSError` for any failure but its absence."""

    def run() -> bool:
        try:
            os.remove(path)
        except FileNotFoundError:
            return False
        return True

    return await asyncio.to_thread(run)


async def entries(folder: str) -> list[str] | None:
    """Every entry of `folder`, by name, or `None` where the folder is
    absent. A name that is not UTF-8 -- which Python carries as lone
    surrogates -- is passed over, as the Rust's `to_str` passes it
    over. Raises `OSError` for any other failure."""

    def run() -> list[str] | None:
        try:
            names = os.listdir(folder)
        except FileNotFoundError:
            return None
        usable: list[str] = []
        for name in names:
            try:
                name.encode("utf-8")
            except UnicodeEncodeError:
                continue
            usable.append(name)
        return usable

    return await asyncio.to_thread(run)


def pretty(value: object) -> bytes:
    """`value` as serde_json's `to_vec_pretty` writes it: two spaces of
    indent, `": "` between a member's name and its value, every
    character but the ones JSON must escape as it is, and no newline at
    the end."""
    import json

    return json.dumps(value, indent=2, ensure_ascii=False).encode("utf-8")
