"""Taking the lock, waiting for it or not.

A wait is a blocking system call, so it is made on a thread of its
own: never on the event loop, and never on the loop's default
executor, which a few waits would exhaust and so stall every file read
the holder needs to finish its turn. A wait is tried at once first,
without blocking, and the thread is started only while another holds
the lock. A waiter cancelled before its thread has the lock lets the
lock go the moment the thread has it, as the Rust's blocking task
drops what nobody awaits.
"""

from __future__ import annotations

import asyncio
import os
import threading

from . import _platform
from .error import LockError
from .held import Held

__all__ = ["wait_exclusive", "try_exclusive", "holder"]


async def wait_exclusive(path: str | os.PathLike[str]) -> Held:
    """Take the exclusive lock on the file at `path`, waiting as long
    as another process holds it. The file is created if absent, and its
    contents are left as they are."""
    held = await _take(os.fspath(path), True)
    if held is None:
        # A waiting lock call returns only with the lock or an error.
        raise LockError("lock", os.fspath(path), "a waiting lock returned without the lock")
    return held


async def try_exclusive(path: str | os.PathLike[str]) -> Held | None:
    """Take the exclusive lock on the file at `path` if nobody holds
    it, and answer `None` at once if somebody does. The file is created
    if absent, and its contents are left as they are."""
    return await _take(os.fspath(path), False)


async def holder(path: str | os.PathLike[str]) -> str | None:
    """What the file at `path` says, read without taking the lock: what
    its holder left there with `Held.write` -- the process id, as the
    Diverge programs write -- trimmed, or `None` for a file that is
    absent or empty. What a second starter reports when `try_exclusive`
    answers `None`, and what a stopper reads to find the process."""
    named = os.fspath(path)

    def read() -> bytes:
        with open(named, "rb") as file:
            return file.read()

    try:
        contents = (await asyncio.to_thread(read)).decode("utf-8")
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError) as error:
        raise LockError("write", named, error) from error
    trimmed = contents.strip()
    return trimmed or None


async def _take(path: str, waiting: bool) -> Held | None:
    """Open the file and lock it: at once, then, where `waiting` and
    another holds it, on a thread of its own."""
    try:
        fd = _platform.open_file(path)
    except OSError as error:
        raise LockError("open", path, error) from error
    try:
        had = _platform.attempt(fd)
    except OSError as error:
        os.close(fd)
        raise LockError("lock", path, error) from error
    if had:
        return Held(path, fd)
    if not waiting:
        os.close(fd)
        return None
    return await _wait(path, fd)


async def _wait(path: str, fd: int) -> Held:
    """The lock on `fd`, waited for on a thread of its own. The thread
    hands the descriptor back through the loop; where nobody is waiting
    any more -- the waiter cancelled, the loop closed -- it lets the
    lock go and closes the file itself."""
    loop = asyncio.get_running_loop()
    future: asyncio.Future[Held] = loop.create_future()

    def settle(error: BaseException | None) -> None:
        # On the loop: the waiter's answer, or the lock let go.
        if future.cancelled():
            if error is None:
                Held(path, fd).release()
            else:
                os.close(fd)
            return
        if error is None:
            future.set_result(Held(path, fd))
        else:
            os.close(fd)
            kind = "lock" if isinstance(error, OSError) else "blocking"
            future.set_exception(LockError(kind, path, error))

    def run() -> None:
        error: BaseException | None = None
        try:
            _platform.wait(fd)
        except BaseException as caught:  # noqa: BLE001 - every failure is handed back
            error = caught
        try:
            loop.call_soon_threadsafe(settle, error)
        except RuntimeError:
            # The loop is closed: nobody waits.
            if error is None:
                Held(path, fd).release()
            else:
                os.close(fd)

    threading.Thread(target=run, name=f"file_lock wait {path}", daemon=True).start()
    return await future
