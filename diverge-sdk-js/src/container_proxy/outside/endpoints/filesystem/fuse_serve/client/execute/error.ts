// What a FUSE serve could not do.

import type { Error as Refusal } from "../../../../../../../shared/error.js";

/** Why a FUSE serve did not open. */
export type ExecuteErrorKind = "send" | "request" | "closed" | "frame" | "unanswered" | "misrouted" | "response" | "refused";

/**
 * A FUSE serve that did not open, or was not answered. `refused` is
 * the proxy's own answer, carried as `refusal`: a path that is not a
 * directory of the container, or one the proxy leaves out. The rest
 * are this end's: the request that would not encode or send, the
 * connection gone, a finish with nothing before it (`unanswered`), a
 * frame this end cannot place, an answer it cannot read.
 */
export class ExecuteError extends globalThis.Error {
  /** Which. */
  readonly kind: ExecuteErrorKind;
  /** The proxy's words, on `refused`. */
  readonly refusal: Refusal | undefined;

  constructor(kind: ExecuteErrorKind, cause?: unknown, refusal?: Refusal) {
    super(`the FUSE serve did not open: ${kind}`, cause === undefined ? undefined : { cause });
    this.name = "ExecuteError";
    this.kind = kind;
    this.refusal = refusal;
  }
}

/** Why an ask was not answered. */
export type AskErrorKind = "encode" | "send" | "unserved" | "closed";

/**
 * An ask that was not answered: it did not encode — a path too long
 * for its prefix; it could not be sent — the scope, or the connection,
 * is gone; the proxy finished the channel with nothing before the
 * finish — it could not serve the ask (`unserved`); or the connection
 * went away with the ask open (`closed`).
 */
export class AskError extends globalThis.Error {
  /** Which. */
  readonly kind: AskErrorKind;

  constructor(kind: AskErrorKind, cause?: unknown) {
    super(`the FUSE serve ask was not answered: ${kind}`, cause === undefined ? undefined : { cause });
    this.name = "AskError";
    this.kind = kind;
  }
}
