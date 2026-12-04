"""The operating system's open and lock calls, chosen by `sys.platform`
at run time.

The rules, the Rust SDK's `file_lock/unix.rs` and `windows.rs` and its
`OpenOptions` exactly, so that a Rust holder, a Node one and a Python
one exclude each other:

1. **The open.** Read and write, created if absent, never truncated.
   On Unix, `os.open` with `O_RDWR | O_CREAT`, mode `0o666` before the
   umask, close-on-exec, as Rust's standard library opens one. On
   Windows, `CreateFileW` with `GENERIC_READ | GENERIC_WRITE`, shared
   for reading, writing and deleting, `OPEN_ALWAYS`, no inheritance --
   the very call Rust's standard library and libuv make -- the handle
   then given a C runtime descriptor in binary mode.
2. **Unix: `flock`.** `LOCK_EX`, with `LOCK_NB` when not waiting;
   `LOCK_UN` to let go. `EWOULDBLOCK` when not waiting is another
   holder; a waiting call interrupted by a signal is made again (Python
   retries `EINTR` itself).
3. **Windows: `LockFileEx` on one sentinel byte.** Windows byte-range
   locks are mandatory, so the lock is taken on ONE byte far past any
   content -- the offset `u64::MAX - 1`, length 1 -- with
   `LOCKFILE_EXCLUSIVE_LOCK`, and `LOCKFILE_FAIL_IMMEDIATELY` when not
   waiting, and an `OVERLAPPED` naming the offset and no event, so the
   call is synchronous. `ERROR_LOCK_VIOLATION` or `ERROR_IO_PENDING`
   when not waiting is another holder. `UnlockFileEx` on the same byte
   lets go. The handle is the descriptor's own, from
   `msvcrt.get_osfhandle`.
"""

from __future__ import annotations

import os
import sys

__all__: list[str] = []

LOCK_OFFSET = (1 << 64) - 2
"""The byte that is locked on Windows: beyond any plausible content."""

_ERROR_LOCK_VIOLATION = 33
_ERROR_IO_PENDING = 997

_GENERIC_READ = 0x8000_0000
_GENERIC_WRITE = 0x4000_0000
_FILE_SHARE_ALL = 0x1 | 0x2 | 0x4
_OPEN_ALWAYS = 4
_FILE_ATTRIBUTE_NORMAL = 0x80
_LOCKFILE_FAIL_IMMEDIATELY = 0x1
_LOCKFILE_EXCLUSIVE_LOCK = 0x2


def open_file(path: str) -> int:
    """The file at `path` opened as rule 1 opens it: a descriptor.
    Raises `OSError`."""
    if sys.platform == "win32":
        import ctypes
        import msvcrt

        kernel32 = _kernel32()
        target = path
        absolute = os.path.abspath(path)
        if len(absolute) >= 248 and not absolute.startswith("\\\\"):
            # A long path, as Rust's standard library passes one.
            target = "\\\\?\\" + absolute
        handle = kernel32.CreateFileW(
            target,
            _GENERIC_READ | _GENERIC_WRITE,
            _FILE_SHARE_ALL,
            None,
            _OPEN_ALWAYS,
            _FILE_ATTRIBUTE_NORMAL,
            None,
        )
        if handle is None or handle == ctypes.c_void_p(-1).value:
            code = ctypes.get_last_error()
            raise ctypes.WinError(code)
        try:
            return msvcrt.open_osfhandle(handle, 0)
        except OSError:
            kernel32.CloseHandle(handle)
            raise
    else:
        return os.open(path, os.O_RDWR | os.O_CREAT | os.O_CLOEXEC, 0o666)


def attempt(fd: int) -> bool:
    """One lock call on `fd`, not waiting: `True` is the lock had,
    `False` another holder. Any other failure raises `OSError`."""
    if sys.platform == "win32":
        import ctypes
        import msvcrt

        overlapped = _overlapped()
        handle = msvcrt.get_osfhandle(fd)
        flags = _LOCKFILE_EXCLUSIVE_LOCK | _LOCKFILE_FAIL_IMMEDIATELY
        if _kernel32().LockFileEx(handle, flags, 0, 1, 0, ctypes.byref(overlapped)):
            return True
        code = ctypes.get_last_error()
        if code in (_ERROR_LOCK_VIOLATION, _ERROR_IO_PENDING):
            return False
        raise ctypes.WinError(code)
    else:
        import fcntl

        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
        return True


def wait(fd: int) -> None:
    """The lock on `fd`, waited for while another holds it: a blocking
    call, made on a thread of its own. A failure raises `OSError`."""
    if sys.platform == "win32":
        import ctypes
        import msvcrt

        overlapped = _overlapped()
        handle = msvcrt.get_osfhandle(fd)
        if not _kernel32().LockFileEx(handle, _LOCKFILE_EXCLUSIVE_LOCK, 0, 1, 0, ctypes.byref(overlapped)):
            raise ctypes.WinError(ctypes.get_last_error())
    else:
        import fcntl

        fcntl.flock(fd, fcntl.LOCK_EX)


def unlock(fd: int) -> None:
    """Let the lock on `fd` go. A failure raises `OSError`."""
    if sys.platform == "win32":
        import ctypes
        import msvcrt

        overlapped = _overlapped()
        handle = msvcrt.get_osfhandle(fd)
        if not _kernel32().UnlockFileEx(handle, 0, 1, 0, ctypes.byref(overlapped)):
            raise ctypes.WinError(ctypes.get_last_error())
    else:
        import fcntl

        fcntl.flock(fd, fcntl.LOCK_UN)


if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    class _OVERLAPPED(ctypes.Structure):
        """`OVERLAPPED`: the offset as two halves, and no event."""

        _fields_ = [
            ("Internal", ctypes.c_size_t),
            ("InternalHigh", ctypes.c_size_t),
            ("Offset", wintypes.DWORD),
            ("OffsetHigh", wintypes.DWORD),
            ("hEvent", wintypes.HANDLE),
        ]

    def _overlapped() -> _OVERLAPPED:
        """The `OVERLAPPED` naming the sentinel byte, and no event, so
        the call is synchronous."""
        return _OVERLAPPED(0, 0, LOCK_OFFSET & 0xFFFF_FFFF, LOCK_OFFSET >> 32, None)

    _loaded: list[ctypes.WinDLL] = []

    def _kernel32() -> ctypes.WinDLL:
        """`kernel32`, its four calls typed, loaded once."""
        if _loaded:
            return _loaded[0]
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateFileW.argtypes = [
            wintypes.LPCWSTR,
            wintypes.DWORD,
            wintypes.DWORD,
            ctypes.c_void_p,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.HANDLE,
        ]
        kernel32.CreateFileW.restype = ctypes.c_void_p
        kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
        kernel32.CloseHandle.restype = wintypes.BOOL
        pointer = ctypes.POINTER(_OVERLAPPED)
        kernel32.LockFileEx.argtypes = [ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, pointer]
        kernel32.LockFileEx.restype = wintypes.BOOL
        kernel32.UnlockFileEx.argtypes = [ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, pointer]
        kernel32.UnlockFileEx.restype = wintypes.BOOL
        _loaded.append(kernel32)
        return kernel32
