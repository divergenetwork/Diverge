// What can go wrong taking a lock.

/**
 * Which: the file could not be created or opened for locking; the
 * lock call itself failed — not "somebody else holds it", which
 * `tryExclusive` answers with `null`, but a failure of the call; the
 * held file could not be written, or read for what its holder left in
 * it; or the thread the wait was made on did not finish.
 */
export type LockErrorKind = "open" | "lock" | "write" | "blocking";

/**
 * A lock that could not be taken, or a lock file that could not be
 * written or read. Each names the file, since a caller holding several
 * is told which.
 */
export class LockError extends Error {
  /** Which. */
  readonly kind: LockErrorKind;
  /** The lock file. */
  readonly path: string;

  constructor(kind: LockErrorKind, path: string, cause?: unknown) {
    super(message(kind, path, cause), cause === undefined ? undefined : { cause });
    this.name = "LockError";
    this.kind = kind;
    this.path = path;
  }
}

/** What each kind says, as the Rust's `Display` says it. */
function message(kind: LockErrorKind, path: string, cause: unknown): string {
  const why = cause instanceof Error ? cause.message : String(cause);
  switch (kind) {
    case "open":
      return `opening the lock file ${path} failed: ${why}`;
    case "lock":
      return `locking ${path} failed: ${why}`;
    case "write":
      return `the lock file ${path} could not be written or read: ${why}`;
    case "blocking":
      return `the task locking ${path} did not finish: ${why}`;
  }
}

/** The Rust module's name for it: `file_lock`'s `Error`. */
export { LockError as Error };
