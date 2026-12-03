"""What can go wrong taking a lock."""

from __future__ import annotations

from typing import Literal

__all__ = ["LockError", "LockErrorKind", "Error"]

LockErrorKind = Literal["open", "lock", "write", "blocking"]
"""Which: the file could not be created or opened for locking; the
lock call itself failed -- not "somebody else holds it", which
`try_exclusive` answers with `None`, but a failure of the call; the
held file could not be written, or read for what its holder left in
it; or the thread the wait was made on did not finish."""


class LockError(Exception):
    """A lock that could not be taken, or a lock file that could not be
    written or read. Each names the file, since a caller holding
    several is told which. The operating system's own error is its
    `__cause__`."""

    kind: LockErrorKind
    """Which."""
    path: str
    """The lock file."""

    def __init__(self, kind: LockErrorKind, path: str, cause: BaseException | str) -> None:
        super().__init__(_message(kind, path, str(cause)))
        self.kind = kind
        self.path = path
        if isinstance(cause, BaseException):
            self.__cause__ = cause


def _message(kind: LockErrorKind, path: str, why: str) -> str:
    """What each kind says, as the Rust's `Display` says it."""
    if kind == "open":
        return f"opening the lock file {path} failed: {why}"
    if kind == "lock":
        return f"locking {path} failed: {why}"
    if kind == "write":
        return f"the lock file {path} could not be written or read: {why}"
    return f"the task locking {path} did not finish: {why}"


Error = LockError
"""The Rust module's name for it: `file_lock`'s `Error`."""
