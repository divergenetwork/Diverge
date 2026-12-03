// What a mount could not do.

/** Why a mount was not made. */
export type ExecuteErrorKind = "send" | "request" | "closed" | "frame" | "unanswered" | "misrouted" | "response" | "refused";

/**
 * A mount that did not happen, or was not answered. `refused` is the
 * proxy's own answer, carried as `refusal`: why it did not make the
 * mount — the path empty or the root, a path already mounted, a mount
 * point it could not make, no FUSE on the host, a session that would
 * not start — and `read-only` from a proxy that misspoke, since a
 * mount is not a mutation of anything a volume keeps. The rest are
 * this end's: the request that would not encode or send, the
 * connection gone, a finish with nothing before it (`unanswered`), a
 * frame this end cannot place, an answer it cannot read.
 */
export class ExecuteError extends Error {
  /** Which. */
  readonly kind: ExecuteErrorKind;
  /** The proxy's words, on `refused`. */
  readonly refusal: string | undefined;

  constructor(kind: ExecuteErrorKind, cause?: unknown, refusal?: string) {
    super(`the mount was not made: ${kind}`, cause === undefined ? undefined : { cause });
    this.name = "ExecuteError";
    this.kind = kind;
    this.refusal = refusal;
  }
}
