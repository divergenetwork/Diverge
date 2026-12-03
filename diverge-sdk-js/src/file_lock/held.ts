// A lock while it is held.

import type { FileHandle } from "node:fs/promises";
import { LockError } from "./error.js";
import { unlock } from "./platform.js";

/**
 * An exclusive lock on one file, held until `release`.
 *
 * Releasing unlocks the file and closes it, in that order; a process
 * that dies holding one is unlocked by the kernel the same way. The
 * file stays on disk. Where the Rust guard lets go when it is dropped,
 * this lets go at `release`, or at the end of an `await using` block,
 * and at nothing else: a lock forgotten is held until the process
 * ends.
 */
export class Held {
  /** The lock file, as the caller named it. */
  readonly path: string;
  /** The open file whose lock this is; `null` once released. */
  #file: FileHandle | null;
  /** The OS handle the lock was taken on. */
  readonly #handle: number;

  /** Pair a locked file with its path and the handle it was locked on. */
  constructor(path: string, file: FileHandle, handle: number) {
    this.path = path;
    this.#file = file;
    this.#handle = handle;
  }

  /**
   * Leave `contents` in the file, replacing whatever was there: what a
   * holder says of itself — its process id, as the Diverge programs
   * write — for whoever finds the file locked and reads it with
   * `holder`. Written from the start of the file, through the same
   * open file, so the lock is untouched.
   */
  async write(contents: Uint8Array | string): Promise<void> {
    const file = this.#file;
    if (file === null) {
      throw new LockError("write", this.path, new Error("the lock was released"));
    }
    const bytes = typeof contents === "string" ? new TextEncoder().encode(contents) : contents;
    try {
      await file.truncate(0);
      await file.write(bytes, 0, bytes.length, 0);
    } catch (error) {
      throw new LockError("write", this.path, error);
    }
  }

  /**
   * Unlock, then close the file. An unlock that fails is not reported,
   * as the Rust's drop reports none: the close that follows lets the
   * lock go regardless. Releasing twice does nothing the second time.
   */
  async release(): Promise<void> {
    const file = this.#file;
    if (file === null) {
      return;
    }
    this.#file = null;
    unlock(this.#handle);
    await file.close().catch(() => undefined);
  }

  /** `release`, for `await using`. */
  async [Symbol.asyncDispose](): Promise<void> {
    await this.release();
  }
}
