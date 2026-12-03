// Taking the lock, waiting for it or not.

import { constants } from "node:fs";
import { open, readFile, type FileHandle } from "node:fs/promises";
import { LockError } from "./error.js";
import { Held } from "./held.js";
import * as platform from "./platform.js";

/**
 * How the file is opened, as the Rust opens it: read and write,
 * created if absent, never truncated. libuv shares it for reading,
 * writing and deleting on Windows, as Rust's standard library does.
 */
const FLAGS = constants.O_RDWR | constants.O_CREAT;

/**
 * Take the exclusive lock on the file at `path`, waiting as long as
 * another process holds it. The file is created if absent, and its
 * contents are left as they are. The wait is a blocking system call,
 * made on a thread of its own so the event loop is not held.
 */
export async function waitExclusive(path: string): Promise<Held> {
  const held = await take(path, true);
  if (held === null) {
    // A waiting lock call returns only with the lock or an error.
    throw new LockError("lock", path, new Error("a waiting lock returned without the lock"));
  }
  return held;
}

/**
 * Take the exclusive lock on the file at `path` if nobody holds it,
 * and answer `null` at once if somebody does. The file is created if
 * absent, and its contents are left as they are.
 */
export async function tryExclusive(path: string): Promise<Held | null> {
  return take(path, false);
}

/**
 * What the file at `path` says, read without taking the lock: what its
 * holder left there with `Held.write` — the process id, as the Diverge
 * programs write — trimmed, or `null` for a file that is absent or
 * empty.
 */
export async function holder(path: string): Promise<string | null> {
  let contents: string;
  try {
    contents = await readFile(path, "utf8");
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === "ENOENT") {
      return null;
    }
    throw new LockError("write", path, error);
  }
  const trimmed = contents.trim();
  return trimmed === "" ? null : trimmed;
}

/** Open the file and lock it: at once, then, where `wait` and another holds it, on a thread of its own. */
async function take(path: string, waiting: boolean): Promise<Held | null> {
  let file: FileHandle;
  try {
    file = await open(path, FLAGS);
  } catch (error) {
    throw new LockError("open", path, error);
  }
  let handle: number;
  try {
    handle = platform.handle(file.fd);
    let outcome = platform.attempt(handle);
    if (outcome.kind === "held" && waiting) {
      try {
        outcome = await platform.wait(handle);
      } catch (error) {
        throw new LockError("blocking", path, error);
      }
    }
    switch (outcome.kind) {
      case "had":
        return new Held(path, file, handle);
      case "held":
        await file.close();
        return null;
      case "failed":
        throw new LockError("lock", path, new Error(`the lock call failed with the code ${outcome.code}`));
    }
  } catch (error) {
    await file.close().catch(() => undefined);
    throw error instanceof LockError ? error : new LockError("lock", path, error);
  }
}
