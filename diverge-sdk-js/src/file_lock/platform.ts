// The operating system's lock calls, through `koffi`.
//
// The rules, the Rust SDK's `file_lock/unix.rs` and `windows.rs`
// exactly, so that a Rust holder and a Node waiter exclude each other:
//
// 1. **Unix: `flock`.** `LOCK_EX`, with `LOCK_NB` when not waiting;
//    `LOCK_UN` to let go. `EWOULDBLOCK` when not waiting is another
//    holder; a waiting call interrupted by a signal (`EINTR`) is made
//    again.
// 2. **Windows: `LockFileEx` on one sentinel byte.** Windows byte-range
//    locks are mandatory, so the lock is taken on ONE byte far past any
//    content — the offset `u64::MAX - 1`, length 1 — with
//    `LOCKFILE_EXCLUSIVE_LOCK`, and `LOCKFILE_FAIL_IMMEDIATELY` when not
//    waiting, and an `OVERLAPPED` naming the offset and no event, so the
//    call is synchronous. `ERROR_LOCK_VIOLATION` or `ERROR_IO_PENDING`
//    when not waiting is another holder. `UnlockFileEx` on the same
//    byte lets go. The handle is the one libuv opened the file with,
//    had from Node's own `uv_get_osfhandle`.
// 3. **A wait is made on its own thread.** A waiting lock call blocks
//    the thread it is made on, so it is made on a worker thread of its
//    own — never on the event loop, and never on libuv's thread pool,
//    which a few waits would exhaust and so stall every file read the
//    holder needs to finish its turn. A wait is tried at once first,
//    without blocking, and the thread is started only while another
//    holds the lock.

import { createRequire } from "node:module";
import { constants } from "node:os";
import { Worker } from "node:worker_threads";
import koffi, { type LibraryHandle } from "koffi";

/** `LOCK_EX`, `LOCK_NB` and `LOCK_UN`: the same on Linux, macOS and the BSDs. */
const LOCK_EX = 2;
const LOCK_NB = 4;
const LOCK_UN = 8;

/** `LOCKFILE_FAIL_IMMEDIATELY` and `LOCKFILE_EXCLUSIVE_LOCK`. */
const LOCKFILE_FAIL_IMMEDIATELY = 1;
const LOCKFILE_EXCLUSIVE_LOCK = 2;

/** `ERROR_LOCK_VIOLATION` and `ERROR_IO_PENDING`: another holds the range. */
const ERROR_LOCK_VIOLATION = 33;
const ERROR_IO_PENDING = 997;

/** The sentinel byte's offset, `u64::MAX - 1`, as `OVERLAPPED` splits it. */
const OFFSET_LOW = 0xffff_fffe;
const OFFSET_HIGH = 0xffff_ffff;

/** The machine as musl names its C library: `x86_64` or `aarch64`. */
const MUSL_ARCH = process.arch === "arm64" ? "aarch64" : "x86_64";

/**
 * The libraries `flock` is looked for in, chosen by `process.platform`
 * at run time: macOS's `libSystem`; on Linux glibc's `libc.so.6`, then
 * musl's (`libc.musl-<arch>.so.1`, and its loader, which is the library
 * itself); and the process's own symbols last.
 */
const LIBC: readonly string[] =
  process.platform === "darwin"
    ? ["/usr/lib/libSystem.B.dylib"]
    : ["libc.so.6", `libc.musl-${MUSL_ARCH}.so.1`, `/lib/ld-musl-${MUSL_ARCH}.so.1`, "libc.so.7", "libc.so"];

/** What the platform answers a lock call with: the lock had, another holder, or an error code. */
export type Outcome = { readonly kind: "had" } | { readonly kind: "held" } | { readonly kind: "failed"; readonly code: number };

/** The calls, loaded once. */
interface Calls {
  /** The OS handle of Node's `fd`: the descriptor itself on Unix. */
  handle(fd: number): number;
  /** One lock call on `handle`, not waiting. */
  attempt(handle: number): Outcome;
  /** The unlock; `0` is success, any other the error code. */
  unlock(handle: number): number;
}

let loaded: Calls | undefined;

/** The calls, loaded the first time they are needed. */
function calls(): Calls {
  loaded ??= process.platform === "win32" ? windows() : unix();
  return loaded;
}

/** The Windows calls — rule 2. */
function windows(): Calls {
  const node = koffi.load(process.execPath);
  const osfhandle = node.func("intptr_t uv_get_osfhandle(int fd)");
  const kernel32 = koffi.load("kernel32.dll");
  const overlapped = koffi.struct({ Internal: "uintptr_t", InternalHigh: "uintptr_t", Offset: "uint32_t", OffsetHigh: "uint32_t", hEvent: "void *" });
  const pointer = koffi.inout(koffi.pointer(overlapped));
  const lockFileEx = kernel32.func("__stdcall", "LockFileEx", "int", ["intptr_t", "uint32_t", "uint32_t", "uint32_t", "uint32_t", pointer]);
  const unlockFileEx = kernel32.func("__stdcall", "UnlockFileEx", "int", ["intptr_t", "uint32_t", "uint32_t", "uint32_t", pointer]);
  const getLastError = kernel32.func("__stdcall", "GetLastError", "uint32_t", []);
  const sentinel = () => ({ Internal: 0, InternalHigh: 0, Offset: OFFSET_LOW, OffsetHigh: OFFSET_HIGH, hEvent: null });
  return {
    handle: (fd) => Number(osfhandle(fd)),
    attempt: (handle) => {
      if (lockFileEx(handle, LOCKFILE_EXCLUSIVE_LOCK | LOCKFILE_FAIL_IMMEDIATELY, 0, 1, 0, sentinel()) !== 0) {
        return { kind: "had" };
      }
      const code = Number(getLastError());
      return code === ERROR_LOCK_VIOLATION || code === ERROR_IO_PENDING ? { kind: "held" } : { kind: "failed", code };
    },
    unlock: (handle) => (unlockFileEx(handle, 0, 1, 0, sentinel()) !== 0 ? 0 : Number(getLastError())),
  };
}

/** The C library, from the first of `LIBC` that loads, else the process's own symbols. */
function libc(): LibraryHandle {
  for (const name of LIBC) {
    try {
      return koffi.load(name);
    } catch {
      // The next.
    }
  }
  return koffi.load(null);
}

/** The Unix calls — rule 1. */
function unix(): Calls {
  const flock = libc().func("int flock(int fd, int operation)");
  // Node's own errno table is the host's: `EWOULDBLOCK` is 11 on Linux
  // and 35 on macOS, and `koffi.errno()` answers the host's `errno`.
  const wouldBlock = new Set([constants.errno.EWOULDBLOCK, constants.errno.EAGAIN]);
  return {
    handle: (fd) => fd,
    attempt: (handle) => {
      if (flock(handle, LOCK_EX | LOCK_NB) === 0) {
        return { kind: "had" };
      }
      const code = koffi.errno();
      return wouldBlock.has(code) ? { kind: "held" } : { kind: "failed", code };
    },
    unlock: (handle) => (flock(handle, LOCK_UN) === 0 ? 0 : koffi.errno()),
  };
}

/** The OS handle of Node's descriptor `fd`. */
export function handle(fd: number): number {
  return calls().handle(fd);
}

/** Take the lock on `handle` if nobody holds it. */
export function attempt(handle: number): Outcome {
  return calls().attempt(handle);
}

/** Let the lock on `handle` go; `0` is success, any other the error code. */
export function unlock(handle: number): number {
  return calls().unlock(handle);
}

/**
 * The waiting thread's program — rule 3: the one blocking lock call,
 * its outcome posted back. It loads `koffi` itself, from the path the
 * parent resolved, and the same libraries the parent does.
 */
const WAITER = `
const { parentPort, workerData } = require("node:worker_threads");
const koffi = require(workerData.koffi);
const { handle, platform, libc } = workerData;
let outcome;
try {
  if (platform === "win32") {
    const kernel32 = koffi.load("kernel32.dll");
    const overlapped = koffi.struct({ Internal: "uintptr_t", InternalHigh: "uintptr_t", Offset: "uint32_t", OffsetHigh: "uint32_t", hEvent: "void *" });
    const lockFileEx = kernel32.func("__stdcall", "LockFileEx", "int", ["intptr_t", "uint32_t", "uint32_t", "uint32_t", "uint32_t", koffi.inout(koffi.pointer(overlapped))]);
    const getLastError = kernel32.func("__stdcall", "GetLastError", "uint32_t", []);
    const sentinel = { Internal: 0, InternalHigh: 0, Offset: ${OFFSET_LOW}, OffsetHigh: ${OFFSET_HIGH}, hEvent: null };
    outcome = lockFileEx(handle, ${LOCKFILE_EXCLUSIVE_LOCK}, 0, 1, 0, sentinel) !== 0 ? { kind: "had" } : { kind: "failed", code: Number(getLastError()) };
  } else {
    let library = null;
    for (const name of libc) {
      try { library = koffi.load(name); break; } catch {}
    }
    const flock = (library ?? koffi.load(null)).func("int flock(int fd, int operation)");
    for (;;) {
      if (flock(handle, ${LOCK_EX}) === 0) { outcome = { kind: "had" }; break; }
      const code = koffi.errno();
      if (code !== ${constants.errno.EINTR}) { outcome = { kind: "failed", code }; break; }
    }
  }
} catch (error) {
  outcome = { kind: "failed", code: -1, message: String(error) };
}
parentPort.postMessage(outcome);
`;

/** Where `koffi` is, for the waiting thread to load it from. */
function koffiPath(): string {
  return createRequire(import.meta.url).resolve("koffi");
}

/**
 * Take the lock on `handle`, waiting while another holds it, on a
 * thread of its own — rule 3. Resolves with the outcome, never
 * `held`; rejects only where the thread itself failed.
 */
export function wait(handle: number): Promise<Outcome> {
  return new Promise((resolve, reject) => {
    const worker = new Worker(WAITER, { eval: true, workerData: { koffi: koffiPath(), handle, platform: process.platform, libc: LIBC } });
    let settled = false;
    worker.once("message", (outcome: Outcome) => {
      settled = true;
      resolve(outcome);
    });
    worker.once("error", (error) => {
      settled = true;
      reject(error);
    });
    worker.once("exit", (code) => {
      if (!settled) {
        reject(new Error(`the waiting thread exited with ${code} and no answer`));
      }
    });
  });
}
