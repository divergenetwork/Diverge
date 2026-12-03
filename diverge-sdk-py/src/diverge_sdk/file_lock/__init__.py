"""One exclusive lock per file, across processes, let go on release.

A lock here is the operating system's advisory lock on a file --
`flock` on Unix, `LockFileEx` on Windows -- taken exclusive and held by
a process for as long as it holds the `Held` guard. It is what two
processes use to take turns at one thing on disk: extracting an
install, initializing a cluster, starting a server that must be the
only one. It is the very lock the Rust SDK's `file_lock` and the
TypeScript SDK's take: the same file, opened the same way, the same
call, the same byte range, so a Python program, a Node one and a Rust
one exclude one another. Held-ness is the lock, not the file's
existence: the kernel lets the lock go when the holder releases it,
closes the file, or dies, so a crashed holder blocks nobody, and the
file itself is never deleted -- removing a file others may be opening
to lock is a race on every platform, and an empty file left behind
costs nothing.

`wait_exclusive` waits until the lock is had; `try_exclusive` answers
at once with `None` when another holds it. Both create the file if it
is absent and leave its contents alone. The contents are the holder's
to write -- `Held.write`, its process id as the Diverge programs leave
it -- and anybody's to read without the lock, `holder`, which is how a
second starter names who holds a root and a stopper finds the process.
Where lock files live is the caller's decision.

There is no shared lock, no reader, no published content and no
listing of holders. A lock is a turn, and a turn is exclusive.

Where the Rust guard lets go when it is dropped, `Held` lets go at
`release()`, at the end of a `with` or `async with` block, or, as a
last resort, when it is collected.
"""

from .error import *
from .held import *
from .lock import *
