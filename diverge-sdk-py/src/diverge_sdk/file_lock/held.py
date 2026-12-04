"""A lock while it is held."""

from __future__ import annotations

import asyncio
import os
from types import TracebackType

from . import _platform
from .error import LockError

__all__ = ["Held"]


class Held:
    """An exclusive lock on one file, held until `release`.

    Releasing unlocks the file and closes it, in that order; a process
    that dies holding one is unlocked by the kernel the same way. The
    file stays on disk. Where the Rust guard lets go when it is
    dropped, this lets go at `release()`, at the end of a `with` or
    `async with` block, or, should it be forgotten, when it is
    collected.
    """

    __slots__ = ("_path", "_fd")

    def __init__(self, path: str, fd: int) -> None:
        """Pair a locked descriptor with its path."""
        self._path = path
        self._fd: int | None = fd

    @property
    def path(self) -> str:
        """The lock file, as the caller named it."""
        return self._path

    async def write(self, contents: bytes | str) -> None:
        """Leave `contents` in the file, replacing whatever was there:
        what a holder says of itself -- its process id, as the Diverge
        programs write -- for whoever finds the file locked and reads it
        with `holder`. Written from the start of the file, through the
        same open file, on a thread, so the lock is untouched."""
        fd = self._fd
        if fd is None:
            raise LockError("write", self._path, "the lock was released")
        data = contents.encode("utf-8") if isinstance(contents, str) else bytes(contents)

        def write() -> None:
            os.lseek(fd, 0, os.SEEK_SET)
            os.ftruncate(fd, 0)
            view = memoryview(data)
            while view:
                view = view[os.write(fd, view) :]

        try:
            await asyncio.to_thread(write)
        except OSError as error:
            raise LockError("write", self._path, error) from error

    def release(self) -> None:
        """Unlock, then close the file. An unlock that fails is not
        reported, as the Rust's drop reports none: the close that
        follows lets the lock go regardless. Releasing twice does
        nothing the second time."""
        fd = self._fd
        if fd is None:
            return
        self._fd = None
        try:
            _platform.unlock(fd)
        except OSError:
            pass
        try:
            os.close(fd)
        except OSError:
            pass

    def __enter__(self) -> Held:
        return self

    def __exit__(self, kind: type[BaseException] | None, value: BaseException | None, traceback: TracebackType | None) -> None:
        self.release()

    async def __aenter__(self) -> Held:
        return self

    async def __aexit__(self, kind: type[BaseException] | None, value: BaseException | None, traceback: TracebackType | None) -> None:
        self.release()

    def __del__(self) -> None:
        self.release()

    def __repr__(self) -> str:
        return f"Held({self._path!r})"
