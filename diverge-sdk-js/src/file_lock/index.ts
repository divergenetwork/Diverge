// One exclusive lock per file, across processes, let go on release.
//
// A lock here is the operating system's advisory lock on a file —
// `flock` on Unix, `LockFileEx` on Windows, called through `koffi` —
// taken exclusive and held by a process for as long as it holds the
// `Held` guard. It is what two processes use to take turns at one
// thing on disk, and the very lock the Rust SDK's `file_lock` takes:
// the same file, opened the same way, the same call, the same byte
// range, so a Node program and a Rust one exclude each other.
// Held-ness is the lock, not the file's existence: the kernel lets the
// lock go when the holder releases it, closes the file, or dies, so a
// crashed holder blocks nobody, and the file itself is never deleted.
//
// `waitExclusive` waits until the lock is had; `tryExclusive` answers
// at once with `null` when another holds it. Both create the file if
// it is absent and leave its contents alone. The contents are the
// holder's to write — `Held.write`, its process id as the Diverge
// programs leave it — and anybody's to read without the lock,
// `holder`.
//
// There is no shared lock, no reader, no published content and no
// listing of holders. A lock is a turn, and a turn is exclusive.
//
// Node only: exported from `@diverge/sdk/node`.

export * from "./error.js";
export * from "./held.js";
export * from "./lock.js";
